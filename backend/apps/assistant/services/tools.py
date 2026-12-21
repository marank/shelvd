"""The tools an AI model has for a person's collection: looking, never changing.

One list for every way in – the MCP endpoint for outside models now, the assistant in the
app later. A tool takes described parameters (`schemas.tools`), runs as the person with
the libraries it may read (`Context`) and answers with a plain shape of its own, not the
API's: games, not copies; no money, people, places or notes, whatever the person's role.
The list is a public interface: add to it freely, changing or removing breaks clients.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from decimal import Decimal
from typing import Any
from uuid import UUID

from django.utils.timezone import localdate
from pydantic import ValidationError

from apps.accounts.models import User
from apps.collection.models import Item, ItemStatus, Library
from apps.collection.selectors.conditions import fact_value, field_value
from apps.collection.selectors.grouping import FIELDS, NONE_KEY, GroupValue, played
from apps.collection.selectors.items import base_queryset, list_items, mark_played
from apps.collection.services.access import role_in
from apps.play.models import PlayStatus
from apps.play.selectors.states import states_of

from ..schemas import GetGameInput, InLibrary, ListValuesInput, NoInput, SearchGamesInput, ToolInput


class ToolError(Exception):
    """The call can't be answered as asked; the message tells the model how to ask again."""


@dataclass(frozen=True)
class Context:
    user: User
    libraries: list[Library]  # what this call may read


@dataclass(frozen=True)
class Tool:
    name: str
    title: str
    description: str
    input: type[ToolInput]
    run: Callable[[Context, Any], dict[str, Any]]


def _library(ctx: Context, wanted: str | None) -> Library:
    if not ctx.libraries:
        raise ToolError("There is no library to read.")
    if wanted is None:
        if len(ctx.libraries) == 1:
            return ctx.libraries[0]
        names = ", ".join(f'"{library.name}"' for library in ctx.libraries)
        raise ToolError(f"There are several libraries, name one: {names}.")
    key = wanted.strip().lower()
    for library in ctx.libraries:
        if key in (str(library.pk), library.name.lower()):
            return library
    raise ToolError(f'No library "{wanted}". Call list_libraries to see them.')


def _labels(item: Item, field: str) -> list[str]:
    return [value.label for value in FIELDS[field](item) if value.key != NONE_KEY]


def _any(wanted: Iterable[str] | None, have: Iterable[str]) -> bool:
    """No wish, or one of the wished names is (part of) one the game has, any case."""
    if not wanted:
        return True
    names = [name.lower() for name in have]
    return any(w.strip().lower() in name for w in wanted if w.strip() for name in names)


def _number(value: Decimal | None) -> float | None:
    return float(value) if value is not None else None


@dataclass
class Game:
    """One game of a library, from its copies."""

    item: Item  # one of its copies: the game's own values are the same on all
    platforms: dict[str, str] = dataclass_field(default_factory=dict)  # name → status there
    short_names: set[str] = dataclass_field(default_factory=set)
    owned: bool = False
    added: Any = None

    def add(self, item: Item) -> None:
        platform = item.release.platform
        self.platforms[platform.name] = played(item).status
        self.short_names.add(platform.short_name)
        self.owned = self.owned or item.status == ItemStatus.OWNED
        self.added = max(self.added or item.created_at, item.created_at)

    @property
    def hours(self) -> Decimal | None:
        return fact_value(self.item, "hltb", "main")

    @property
    def score(self) -> Decimal | None:
        return field_value(self.item, "game.critic_score")

    @property
    def year(self) -> int | None:
        day = self.item.release.work.first_release_date
        return day.year if day else None

    def out(self) -> dict[str, Any]:
        work = self.item.release.work
        return {
            "id": str(work.pk),
            "title": work.title,
            "platforms": sorted(self.platforms),
            "genres": _labels(self.item, "game.genres"),
            "series": _labels(self.item, "game.series"),
            "first_released": self.year,
            "hours_main_story": _number(self.hours),
            "hours_completionist": _number(fact_value(self.item, "hltb", "complete")),
            "critic_score": _number(self.score),
            "play_status": played(self.item).anywhere,
            # The person's own, 1–10; null: not rated.
            "my_rating": played(self.item).rating,
            # Only where it says more than the game's status: several platforms.
            "play_status_by_platform": self.platforms if len(self.platforms) > 1 else None,
        }


SEARCH_READS = [
    "game.genres", "game.series", "game.franchises", "game.modes", "game.time_main",
    "play.anywhere", "play.rating",
]  # fmt: skip
SORTS: dict[str, tuple[Callable[[Game], Any], bool]] = {
    "shortest": (lambda g: g.hours, False),
    "longest": (lambda g: g.hours, True),
    "best_rated": (lambda g: g.score, True),
    "my_favourites": (lambda g: played(g.item).rating, True),
    "newest": (lambda g: g.item.release.work.first_release_date, True),
    "oldest": (lambda g: g.item.release.work.first_release_date, False),
    "recently_added": (lambda g: g.added, True),
}


def _games(library: Library, user: User, query: str = "") -> list[Game]:
    """The library's games in title order, each with its platforms."""
    games: dict[UUID, Game] = {}
    for item in list_items(library, query=query, user=user, reads=SEARCH_READS):
        games.setdefault(item.release.work_id, Game(item)).add(item)
    return list(games.values())


def _in_range(value: float | int | None, low: float | None, high: float | None) -> bool:
    if value is None:
        return False
    return (low is None or value >= low) and (high is None or value <= high)


def _wanted(game: Game, q: SearchGamesInput) -> bool:
    item = game.item
    by_length = q.max_hours is not None or q.min_hours is not None
    by_year = q.released_from is not None or q.released_until is not None
    return (
        (q.include_sold or game.owned)
        and _any(q.genres, _labels(item, "game.genres"))
        and _any(q.platforms, [*game.platforms, *game.short_names])
        and _any(q.series, [*_labels(item, "game.series"), *_labels(item, "game.franchises")])
        and _any(q.modes, _labels(item, "game.modes"))
        and (not q.play_status or played(item).anywhere in q.play_status)
        and (
            not by_length
            or (game.hours is None and q.include_unknown_length)
            or _in_range(_number(game.hours), q.min_hours, q.max_hours)
        )
        and (q.min_score is None or _in_range(_number(game.score), q.min_score, None))
        and (q.min_my_rating is None or _in_range(played(item).rating, q.min_my_rating, None))
        and (not by_year or _in_range(game.year, q.released_from, q.released_until))
    )


def _sorted(games: list[Game], sort: str) -> list[Game]:
    """By the wished order, games without that value last; titles break ties."""
    if sort not in SORTS:
        return games
    key, descending = SORTS[sort]
    known = [game for game in games if key(game) is not None]
    known.sort(key=key, reverse=descending)
    return known + [game for game in games if key(game) is None]


def search_games(ctx: Context, q: SearchGamesInput) -> dict[str, Any]:
    library = _library(ctx, q.library)
    found = [game for game in _games(library, ctx.user, q.query or "") if _wanted(game, q)]
    return {
        "library": library.name,
        "total": len(found),
        "games": [game.out() for game in _sorted(found, q.sort)[: q.limit]],
    }


def _copy(item: Item) -> dict[str, Any]:
    release = item.shown
    return {
        "platform": release.platform.name,
        "edition": release.edition or None,
        "region": release.region,
        "format": item.format,
        "status": item.status,
        "completeness": item.completeness or None,
        "condition": item.condition or None,
        "publisher": release.publisher.name if release.publisher else None,
        "released": release.release_date.isoformat() if release.release_date else None,
        "players_offline": release.players_offline,
        "players_online": release.players_online,
        "added": localdate(item.created_at).isoformat(),
    }


def get_game(ctx: Context, q: GetGameInput) -> dict[str, Any]:
    library = _library(ctx, q.library)
    items = list(base_queryset(library).filter(release__work_id=q.game_id))
    if not items:
        raise ToolError(f'No game with the id "{q.game_id}" in "{library.name}".')
    mark_played(ctx.user, items)
    game = Game(items[0])
    for item in items:
        game.add(item)
    work = items[0].release.work
    facts = {fact.source: fact for fact in work.facts.all()}
    return {
        **game.out(),
        "library": library.name,
        "summary": work.summary or None,
        "franchises": _labels(items[0], "game.franchises"),
        "developers": _labels(items[0], "game.developers"),
        "modes": list(work.game_modes),
        "perspectives": list(work.perspectives),
        "languages": sorted(work.languages),
        "hours_main_plus_extras": _number(fact_value(items[0], "hltb", "extra")),
        "critics_recommending_percent": _number(fact_value(items[0], "opencritic", "recommended")),
        "more_at": [fact.url for fact in facts.values() if fact.url],
        "copies": [_copy(item) for item in items],
        "play": [
            {
                "platform": state.platform.name,
                "status": state.status,
                "completed_100_percent": state.completed,
                "finished_on": state.finished_on.isoformat() if state.finished_on else None,
            }
            for state in states_of(ctx.user, [work.pk])
        ],
    }


VALUE_FIELDS = {
    "genres": "game.genres",
    "platforms": "platform.name",
    "series": "game.series",
    "franchises": "game.franchises",
    "modes": "game.modes",
    "perspectives": "game.perspectives",
    "developers": "game.developers",
    "play_status": "play.anywhere",
}


def list_values(ctx: Context, q: ListValuesInput) -> dict[str, Any]:
    library = _library(ctx, q.library)
    field = VALUE_FIELDS[q.field]
    values: dict[str, GroupValue] = {}
    games: dict[str, set[UUID]] = {}  # per value: a game owned twice counts once
    for item in list_items(library, user=ctx.user, reads=[field]):
        for value in FIELDS[field](item):
            if value.key != NONE_KEY:
                values[value.key] = value
                games.setdefault(value.key, set()).add(item.release.work_id)
    listed = sorted(values.values(), key=lambda value: value.sort)
    return {
        "library": library.name,
        "field": q.field,
        "values": [{"name": value.label, "games": len(games[value.key])} for value in listed],
    }


def list_libraries(ctx: Context, q: NoInput) -> dict[str, Any]:
    return {
        "libraries": [
            {
                "id": str(library.pk),
                "name": library.name,
                "your_role": role_in(library, ctx.user),
                "copies": library.items.count(),
            }
            for library in ctx.libraries
        ]
    }


def call(ctx: Context, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Run a tool with arguments as a model sent them; `ToolError` says how to ask again."""
    tool = TOOLS.get(name)
    if tool is None:
        raise ToolError(f'There is no tool "{name}".')
    try:
        validated = tool.input.model_validate(arguments)
    except ValidationError as exc:
        problems = "; ".join(
            f"{'.'.join(str(part) for part in problem['loc']) or 'arguments'}: {problem['msg']}"
            for problem in exc.errors()
        )
        raise ToolError(f"Invalid arguments – {problems}") from exc
    return tool.run(ctx, validated)


STATUSES = ", ".join(PlayStatus.values)
TOOLS: dict[str, Tool] = {
    tool.name: tool
    for tool in (
        Tool(
            "search_games",
            "Search the collection",
            "Find games the person owns, by any mix of genre, platform, series, game mode, "
            f"how far they are with it ({STATUSES}), their own rating of it (1–10, where "
            "they gave one), length and critic score. One result per "
            "game, whatever number of copies or platforms. Use it for questions like what to "
            "play next, something short, or what is still unplayed. Only what is in the "
            "collection is found: say so rather than naming games from memory.",
            SearchGamesInput,
            search_games,
        ),
        Tool(
            "get_game",
            "Details of a game",
            "Everything about one game of the collection: what it is about, genres, modes, "
            "how long it takes, its score, the person's copies and how far they are with it "
            "on each platform.",
            GetGameInput,
            get_game,
        ),
        Tool(
            "list_values",
            "List genres, platforms, series …",
            "The genres, platforms, series, franchises, game modes, perspectives, developers "
            "or play statuses that occur in the collection, with the number of games for "
            "each. Call it before filtering by a name you are not sure of.",
            ListValuesInput,
            list_values,
        ),
        Tool(
            "list_libraries",
            "List the libraries",
            "The game libraries this access can read. Only needed when there are several.",
            NoInput,
            list_libraries,
        ),
    )
}

__all__ = ["TOOLS", "Context", "InLibrary", "Tool", "ToolError", "call"]
