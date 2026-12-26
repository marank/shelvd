"""What the tools take: their parameters, described for the model that calls them (the
JSON Schema of these is what an MCP client sees). English: models read it, not people."""

from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from apps.catalog.models import Region
from apps.collection.models import Completeness, Condition, ItemFormat
from apps.play.models import PlayStatus
from apps.tracking.models import TrackingStatus

Sort = Literal[
    "title", "shortest", "longest", "best_rated", "my_favourites", "newest", "oldest",
    "recently_added", "random",
]  # fmt: skip
ValueField = Literal[
    "genres", "platforms", "series", "franchises", "modes", "perspectives", "developers",
    "publishers", "play_status",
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


class GameFilters(ToolInput):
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
    perspectives: list[str] | None = Field(
        None, description='Any of these perspectives, e.g. "First person", "Side view".'
    )
    developers: list[str] | None = Field(None, description="By any of these developers.")
    publishers: list[str] | None = Field(
        None,
        description=(
            "A copy of it was published by any of these – the company on the box, which "
            'for physical editions is often a small label ("Limited Run Games").'
        ),
    )
    languages: list[str] | None = Field(
        None,
        description=(
            'Playable in any of these languages, English names ("German"): its texts, '
            "subtitles or voices. Games whose languages aren't known never match."
        ),
    )
    min_players_offline: int | None = Field(
        None,
        ge=1,
        description=(
            "At least this many can play together on one device. Games whose number isn't "
            'recorded never match; the mode "Split screen" or "Co-operative" may find more.'
        ),
    )
    min_players_online: int | None = Field(
        None, ge=1, description="At least this many can play together online, where recorded."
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
    # About the copy on the shelf. Several of these at once ask for one copy that fits all.
    regions: list[Region] | None = Field(
        None,
        description=(
            "A copy from any of these regions, as printed on the box: pal (Europe in "
            "general), de, uk, fr, na (North America), jp, asia, kr, world, other."
        ),
    )
    editions: list[str] | None = Field(
        None, description='A copy of an edition named like any of these ("Collector").'
    )
    formats: list[ItemFormat] | None = Field(
        None, description="A copy that is physical (disc, cartridge) or digital."
    )
    conditions: list[Condition] | None = Field(
        None, description="A copy in any of these conditions, where one is recorded."
    )
    completeness: list[Completeness] | None = Field(
        None,
        description=(
            "A copy that is sealed, complete (box, game and manual), box_and_game (no "
            "manual) or loose (disc or cartridge only), where that is recorded."
        ),
    )
    age_ratings: list[str] | None = Field(
        None,
        description=(
            'A copy whose box carries any of these age ratings, as written there ("USK 6", '
            '"PEGI 12"); many copies have none recorded.'
        ),
    )
    added_from: date | None = Field(
        None, description="A copy that came into the collection on this day or later."
    )
    added_until: date | None = Field(
        None, description="A copy that came into the collection on this day or earlier."
    )


class SearchGamesInput(GameFilters, InLibrary):
    similar_to: UUID | None = Field(
        None,
        description=(
            "The id of a game of the collection: only games like it (sharing series, "
            "franchise, developer or genres), the closest first unless sort says otherwise, "
            'each with what it shares. For "something like …", together with any filter.'
        ),
    )
    sort: Sort | None = Field(
        None,
        description=(
            'Default: by title – with similar_to, the closest first. "random" draws games: '
            'for "surprise me".'
        ),
    )
    limit: int = Field(25, ge=1, le=50)
    offset: int = Field(
        0, ge=0, description="Skip this many, to read on where the last call ended (not random)."
    )


class CheckTitlesInput(InLibrary):
    titles: list[Annotated[str, Field(max_length=200)]] = Field(
        min_length=1,
        max_length=300,
        description="The titles to look for, one per game, as the person gave them.",
    )
    platforms: list[str] | None = Field(
        None, description='Only games owned on any of these platforms: name or short name ("PS5").'
    )
    publishers: list[str] | None = Field(
        None,
        description=(
            "Only copies published by any of these – for a list of one publisher's releases, "
            "where the same game from another publisher doesn't count."
        ),
    )


class GetGameInput(InLibrary):
    game_id: UUID = Field(description="The id of a game from search_games.")


class ListValuesInput(InLibrary):
    field: ValueField = Field(description="Which values to list, with how many games have each.")


class SeriesOverviewInput(InLibrary):
    name: str = Field(
        min_length=2, max_length=200, description='A series or franchise, e.g. "Metroid".'
    )


class CollectionStatsInput(InLibrary):
    pass


class ListUpcomingInput(ToolInput):
    include_released: bool = Field(
        True, description="Also games that are out already but not in the collection yet."
    )


class WishDetails(ToolInput):
    model_config = ConfigDict(str_strip_whitespace=True)

    shop: str | None = Field(None, max_length=200, description="Where it was or will be bought.")
    price: float | None = Field(None, ge=0, le=999_999, description="What it costs, in euros.")
    ordered_on: date | None = Field(None, description="The day it was ordered or bought.")


class AddToWishlistInput(WishDetails):
    title: str = Field(min_length=2, max_length=200, description="The game's title.")
    platform: str | None = Field(
        None,
        max_length=100,
        description='For which platform: name or short name ("Switch"). Only what the person said.',
    )
    region: Region | None = Field(
        None,
        description="Only if the person wants a particular one; else Europe's, if there is one.",
    )
    choice: str | None = Field(
        None,
        max_length=200,
        description="One of the options an earlier call gave, exactly as it was given.",
    )
    enter_by_hand: bool = Field(
        False,
        description="Enter the game as given, with title and platform. Only after a call "
        "without it found nothing, or the person said it is none of the options.",
    )
    release_date: str | None = Field(
        None,
        max_length=20,
        description="Only with enter_by_hand, if the person said when it comes out: "
        "2017-04-28, 2017-04, 2017-Q2, 2017-H1, 2017, or tba = announced without a date.",
    )
    status: TrackingStatus = Field(
        TrackingStatus.WATCHING,
        description="watching = would like to have it; preordered; bought = paid, not here yet.",
    )
    note: str | None = Field(None, max_length=2000, description="A note for the person.")


class UpdateWishlistInput(WishDetails):
    entry_id: UUID = Field(description="The entry_id of an entry from list_upcoming.")
    platform: str | None = Field(
        None,
        max_length=100,
        description="Change only this platform of an entry with several; it then becomes an "
        "entry of its own. Needed when one of them is preordered or bought.",
    )
    status: TrackingStatus | None = Field(
        None,
        description="watching = would like to have it; preordered; bought = paid, not here yet.",
    )
    add_note: str | None = Field(
        None, max_length=2000, description="Added below the notes that are there."
    )
    clear: list[Literal["shop", "price", "ordered_on"]] = Field(
        [], max_length=3, description="Details to remove."
    )


class PlayHistoryInput(ToolInput):
    play_status: list[PlayStatus] | None = Field(
        None, description="Only these statuses; leave out for all but unplayed."
    )
    finished_from: date | None = Field(
        None, description="Finished on this day or later. Entries without a day never match."
    )
    finished_until: date | None = Field(None, description="Finished on this day or earlier.")
    limit: int = Field(50, ge=1, le=100)


class MyListsInput(ToolInput):
    name: str | None = Field(
        None,
        max_length=200,
        description="The list to read. Leave out for the names of all lists.",
    )
