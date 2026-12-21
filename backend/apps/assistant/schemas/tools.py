"""What the tools take: their parameters, described for the model that calls them (the
JSON Schema of these is what an MCP client sees). English: models read it, not people."""

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from apps.play.models import PlayStatus

Sort = Literal[
    "title", "shortest", "longest", "best_rated", "my_favourites", "newest", "oldest",
    "recently_added",
]  # fmt: skip
ValueField = Literal[
    "genres", "platforms", "series", "franchises", "modes", "perspectives", "developers",
    "play_status",
]  # fmt: skip


class ToolInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class InLibrary(ToolInput):
    library: str | None = Field(
        None,
        description=(
            "Name or id of the library to look in (see list_libraries). "
            "Leave out when there is only one."
        ),
    )


class NoInput(ToolInput):
    pass


class SearchGamesInput(InLibrary):
    query: str | None = Field(
        None, description="Words that must appear in title, series, genre, platform or company."
    )
    genres: list[str] | None = Field(
        None, description="Any of these genres (names as list_values gives them)."
    )
    platforms: list[str] | None = Field(
        None, description='Owned on any of these platforms: name or short name ("Switch").'
    )
    series: list[str] | None = Field(None, description="Part of any of these series or franchises.")
    modes: list[str] | None = Field(
        None, description='Any of these game modes, e.g. "Single player", "Co-operative".'
    )
    play_status: list[PlayStatus] | None = Field(
        None,
        description=(
            "How far the person is with the game on any platform: unplayed, started, paused "
            "(to be picked up again), finished, dropped (won't be picked up again)."
        ),
    )
    max_hours: float | None = Field(
        None, ge=0, description="At most this many hours for the main story."
    )
    min_hours: float | None = Field(
        None, ge=0, description="At least this many hours for the main story."
    )
    include_unknown_length: bool = Field(
        False, description="With max_hours/min_hours: also games whose length isn't known."
    )
    min_score: float | None = Field(
        None, ge=0, le=100, description="Critic score of at least this."
    )
    min_my_rating: int | None = Field(
        None,
        ge=1,
        le=10,
        description=(
            "The person's own rating (1–10) of at least this: the games they liked. Most "
            "games are not rated, and those never match."
        ),
    )
    released_from: int | None = Field(None, description="First released in this year or later.")
    released_until: int | None = Field(None, description="First released in this year or earlier.")
    include_sold: bool = Field(False, description="Also games whose copies were all sold.")
    sort: Sort = "title"
    limit: int = Field(25, ge=1, le=50)


class GetGameInput(InLibrary):
    game_id: UUID = Field(description="The id of a game from search_games.")


class ListValuesInput(InLibrary):
    field: ValueField = Field(description="Which values to list, with how many games have each.")
