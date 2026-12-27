from typing import Literal
from uuid import UUID

from ninja import Schema
from pydantic import Field


class ShownGame(Schema):
    id: UUID
    title: str = Field(max_length=300)


class AttachedGame(Schema):
    kind: Literal["work", "release", "item"]
    id: UUID


# A question may carry a pasted list ("which of these do I have?"): a few hundred lines.
MAX_MESSAGE = 40_000


class MessageIn(Schema):
    role: Literal["user", "assistant"]
    text: str = Field(max_length=MAX_MESSAGE)
    # An answer's games, so "the second one" still means something in the next question.
    games: list[ShownGame] = Field(default=[], max_length=12)
    changes: list[UUID] = Field(default=[], max_length=12)  # changes proposed with it
    # A question's: the game the person had open and left attached.
    attached: AttachedGame | None = None


class AskIn(Schema):
    library_id: UUID
    # The conversation so far, the new question last. It lives in the browser only.
    messages: list[MessageIn] = Field(min_length=1, max_length=24)


class GameCard(Schema):
    id: UUID  # the game: /works/<id>
    title: str
    cover_url: str | None
    cover_aspect: float | None
    platforms: list[str]
    hours: float | None  # main story
    play_status: str
    reason: str  # why the assistant names it


class WebSource(Schema):
    url: str
    title: str


class AskEvent(Schema):
    """One line of an answer in the making (`application/x-ndjson`, a JSON object each):
    any number of `step`s – what the assistant is looking up –, then one `answer` or one
    `error`."""

    type: Literal["step", "answer", "error"]
    # step: what is being looked up; answer: the answer; error: why there is none.
    text: str
    games: list[GameCard] = []  # answer only
    changes: list[UUID] = []  # answer only: changes proposed, to be shown and applied
    sources: list[WebSource] = []  # answer only: pages of the web it rests on
    remaining: int | None = None  # questions left today (answer, error)


class AssistantStatusOut(Schema):
    enabled: bool
    limit: int
    remaining: int
