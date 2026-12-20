from typing import Literal
from uuid import UUID

from ninja import Schema
from pydantic import Field


class ShownGame(Schema):
    id: UUID
    title: str = Field(max_length=300)


class MessageIn(Schema):
    role: Literal["user", "assistant"]
    text: str = Field(max_length=4000)
    # An answer's games, so "the second one" still means something in the next question.
    games: list[ShownGame] = Field(default=[], max_length=12)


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


class AskOut(Schema):
    text: str
    games: list[GameCard]
    remaining: int  # questions left today


class AssistantStatusOut(Schema):
    enabled: bool
    limit: int
    remaining: int
