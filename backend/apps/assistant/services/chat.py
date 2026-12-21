"""The assistant in the app: a question about a library in, an answer with games out.

The model (whichever `AssistantSource` is switched on) sees the library only through the
tools of `services.tools`, run here as the asking person. It answers in a fixed shape –
a text and the games it names, by id – and the cards the person sees are built from our
own data for those ids, so a title or a cover never comes from the model. Nothing of the
conversation is stored: the browser sends it along with each question. Kept is only how
often a person asked today (`Usage`), for the limit an admin sets.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from django.db.models import F
from django.utils.timezone import localdate
from django.utils.translation import gettext as _
from ninja.errors import HttpError

from apps.accounts.models import User
from apps.collection.models import Item, Library
from apps.collection.selectors.conditions import fact_value
from apps.collection.selectors.grouping import played
from apps.collection.selectors.items import base_queryset, mark_played
from apps.providers.services.integrations import config
from apps.providers.sources.base import (
    AssistantSource,
    ChatTurn,
    ProviderError,
    ToolOutcome,
    ToolSpec,
)
from apps.providers.sources.registry import assistant_source

from ..models import Usage
from ..schemas import MessageIn
from .tools import TOOLS, Context, ToolError, call

MAX_CARDS = 8
# The library is the one the person has open; there is nothing to choose.
OFFERED = ("search_games", "get_game", "list_values")

SYSTEM = """\
You are the assistant inside shelvd, an app in which people keep their video game \
collection. The person talking to you is looking at one of their libraries and asks \
things like what to play next, what fits a mood, what is short, or what they own of a kind.

Your tools read that library: the games in it, their platforms, genres, series, how long \
they take, critic scores where known, and how far this person is with each game \
(unplayed, started, paused – meant to be picked up again –, finished, dropped – not to be \
suggested again unless asked). Where the person rated a game themselves (`my_rating`, \
1–10) that is the best sign of their taste: when they ask what they might like, look at \
what they rated highly (sort `my_favourites`) and recommend unplayed games in that vein; \
most games carry no rating, which says nothing against them. Look things up before you \
answer; the library can hold hundreds of games, so filter and sort with the tools' \
parameters instead of reading everything. If you are unsure how a genre or platform is \
spelled there, list the values first.

Recommend and name only games the tools returned: the person wants to know about what is \
on their shelf, not what exists. What the collection does not record – whether a game has \
quests, how hard it is, what its mood is – you may add from what you know about the game, \
and say so plainly when you are not sure about a lesser-known title. If nothing in the \
library fits, say that and offer the nearest thing that does.

Your answer has two parts. `text` is what you say to the person: short, in the language \
they write in, in plain sentences without Markdown, headings or lists. `games` are the \
games you recommend or talk about, best first, at most eight, each with the id the tools \
gave and one sentence of `reason` written for this person and this question. The app shows \
each of them as a card with cover, platforms and length, so do not repeat those details or \
enumerate the games again in `text`. Leave `games` empty when the answer is not about \
particular games.

The tools cannot change anything, and they know nothing of prices, people, places or \
notes; if asked about those, say they are not available to you.\
"""

ANSWER_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "text": {"type": "string"},
        "games": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"id": {"type": "string"}, "reason": {"type": "string"}},
                "required": ["id", "reason"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["text", "games"],
    "additionalProperties": False,
}


@dataclass(frozen=True)
class Card:
    id: UUID
    title: str
    cover_url: str | None
    cover_aspect: float | None
    platforms: list[str]
    hours: float | None
    play_status: str
    reason: str


@dataclass(frozen=True)
class Answer:
    text: str
    games: list[Card]
    remaining: int


def limit() -> int:
    return max(int(config("claude").value("daily_limit") or 0), 0)


def remaining(user: User) -> int:
    used = Usage.objects.filter(user=user, day=localdate()).values_list("questions", flat=True)
    return max(limit() - (used.first() or 0), 0)


def _count(user: User, questions: int = 0, tokens_in: int = 0, tokens_out: int = 0) -> None:
    Usage.objects.get_or_create(user=user, day=localdate())
    Usage.objects.filter(user=user, day=localdate()).update(
        questions=F("questions") + questions,
        input_tokens=F("input_tokens") + tokens_in,
        output_tokens=F("output_tokens") + tokens_out,
    )


def _turns(messages: list[MessageIn]) -> list[ChatTurn]:
    if messages[-1].role != "user" or not messages[-1].text.strip():
        raise HttpError(400, _("Ask a question."))
    turns: list[ChatTurn] = []
    for message in messages:
        text = message.text.strip()
        if message.role == "assistant" and message.games:
            shown = "; ".join(f"{game.title} (id {game.id})" for game in message.games)
            text = f"{text}\n\n[Games shown with this answer: {shown}]"
        if not text:
            continue
        if turns and turns[-1].role == message.role:  # the service wants them to alternate
            turns[-1] = ChatTurn(message.role, f"{turns[-1].text}\n\n{text}")
        else:
            turns.append(ChatTurn(message.role, text))
    while turns and turns[0].role != "user":
        turns.pop(0)
    return turns


def _cards(library: Library, user: User, named: list[tuple[UUID, str]]) -> list[Card]:
    """Cards for the games the model named – those that are in the library, from our data."""
    reasons: dict[UUID, str] = {}
    for game_id, reason in named:
        reasons.setdefault(game_id, reason)  # the first mention of a game counts
    items = list(base_queryset(library).filter(release__work_id__in=reasons))
    mark_played(user, items)
    by_game: dict[UUID, list[Item]] = {}
    for item in items:
        by_game.setdefault(item.release.work_id, []).append(item)
    cards = []
    for game_id in reasons:
        copies = by_game.get(game_id)
        if not copies:
            continue
        shown = next((copy for copy in copies if copy.cover_url), copies[0])
        hours = fact_value(shown, "hltb", "main")
        cards.append(
            Card(
                id=game_id,
                title=shown.release.work.title,
                cover_url=shown.cover_url,
                cover_aspect=shown.cover_aspect,
                platforms=sorted({copy.release.platform.name for copy in copies}),
                hours=float(hours) if hours is not None else None,
                play_status=played(shown).anywhere,
                reason=reasons[game_id],
            )
        )
    return cards[:MAX_CARDS]


def _named(games: Any) -> list[tuple[UUID, str]]:
    named = []
    for game in games if isinstance(games, list) else []:
        try:
            named.append((UUID(str(game["id"])), str(game.get("reason") or "")))
        except KeyError, TypeError, ValueError:
            continue  # an id the model made up
    return named


def ask(user: User, library: Library, messages: list[MessageIn]) -> Answer:
    source: AssistantSource | None = assistant_source()
    if source is None:
        raise HttpError(404, _("The assistant is switched off."))
    turns = _turns(messages)
    if remaining(user) <= 0:
        raise HttpError(429, _("You have used up today's questions. Tomorrow there are new ones."))
    _count(user, questions=1)  # before the call: a question that fails has cost something too

    ctx = Context(user=user, libraries=[library])

    def run_tool(name: str, arguments: dict[str, Any]) -> ToolOutcome:
        if name not in OFFERED:
            return ToolOutcome(f'There is no tool "{name}".', is_error=True)
        try:
            return ToolOutcome(json.dumps(call(ctx, name, arguments), ensure_ascii=False))
        except ToolError as exc:
            return ToolOutcome(str(exc), is_error=True)

    tools = [
        ToolSpec(tool.name, tool.description, tool.input.model_json_schema())
        for tool in (TOOLS[name] for name in OFFERED)
    ]
    try:
        answer = source.answer(SYSTEM, turns, tools, run_tool, ANSWER_SCHEMA)
    except ProviderError as exc:
        raise HttpError(502, str(exc)) from exc
    _count(user, tokens_in=answer.input_tokens, tokens_out=answer.output_tokens)
    try:
        said = json.loads(answer.text)
        text = str(said["text"]).strip()
    except (ValueError, KeyError, TypeError) as exc:
        raise HttpError(502, _("The assistant's answer could not be read.")) from exc
    return Answer(
        text=text,
        games=_cards(library, user, _named(said.get("games"))),
        remaining=remaining(user),
    )
