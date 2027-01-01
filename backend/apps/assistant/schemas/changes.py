"""What `propose_changes` takes (for models, in English) and how proposed changes are shown
to the person who applies them."""

from collections.abc import Iterable
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from ninja import Schema
from pydantic import Field

from apps.catalog.models import Region
from apps.catalog.schemas import PlatformOut
from apps.collection.models import Completeness, Condition, ItemFormat, ItemStatus, Layout
from apps.collection.selectors.conditions import KNOWN
from apps.play.models import PlayStatus
from apps.play.models.rating import HIGHEST, LOWEST

from .tools import GameFilters, InLibrary, ToolInput

Names = list[str] | None
Clearable = Literal[
    "genres", "developers", "series", "franchises", "modes", "perspectives",
    "first_release_date", "summary", "summary_de", "summary_en", "release_title", "edition",
    "publisher",
    "release_developers", "release_date", "age_rating", "product_code", "release_number",
    "players_offline", "players_online", "copy_title", "condition", "completeness", "location",
    "owner", "acquired_on", "purchase_price", "current_value", "tags", "notes",
    "finished_on", "my_rating",
]  # fmt: skip


class NewValues(ToolInput):
    # The game, the same in every library (admins only).
    title: str | None = Field(None, max_length=300, description="Game: its title.")
    genres: Names = Field(None, description="Game: all its genres, replacing the present ones.")
    developers: Names = Field(None, description="Game: the studios that made it (all of them).")
    series: Names = Field(None, description='Game: its series, e.g. "Super Mario" (all).')
    franchises: Names = Field(None, description='Game: its brands, e.g. "Mario" (all).')
    modes: Names = Field(None, description='Game: modes, e.g. "Single player" (all).')
    perspectives: Names = Field(None, description='Game: e.g. "Side view" (all).')
    first_release_date: str | None = Field(
        None,
        description="Game: first released anywhere; written like release_date, as exact as known.",
    )
    summary_de: str | None = Field(
        None, max_length=5000, description="Game: what it is about, in German."
    )
    summary_en: str | None = Field(
        None, max_length=5000, description="Game: what it is about, in English."
    )
    summary: str | None = Field(
        None,
        max_length=5000,
        description="Game: the same in the person's language; better name the language.",
    )
    # The release: a box of the game on one platform (admins only).
    publisher: str | None = Field(None, max_length=200, description="Release: who published it.")
    platform: str | None = Field(None, description="Release: the platform it is for.")
    region: Region | None = Field(None, description="Release: the region on the box.")
    edition: str | None = Field(None, max_length=200, description='Release: "Limited Edition" …')
    release_title: str | None = Field(
        None, max_length=300, description="Release: a title that differs from the game's."
    )
    release_developers: Names = Field(
        None, description="Release: studios that worked on this port only."
    )
    release_date: str | None = Field(
        None, description="Release: 2017-04-28, 2017-04, 2017-Q2, 2017-H1, 2017 or tba."
    )
    age_rating: str | None = Field(None, max_length=40, description='Release: "USK 12" …')
    product_code: str | None = Field(None, max_length=60, description="Release: code on the case.")
    release_number: int | None = Field(
        None, ge=0, le=2_000_000_000, description="Release: number in a numbered line."
    )
    players_offline: int | None = Field(None, ge=1, le=999, description="Release.")
    players_online: int | None = Field(None, ge=1, le=9999, description="Release.")
    # The person's copy, in their library only.
    owner: str | None = Field(
        None, max_length=200, description='Copy: whose it is, as the person said it; "me" for them.'
    )
    location: str | None = Field(None, max_length=200, description="Copy: where it is kept.")
    status: ItemStatus | None = Field(None, description="Copy: owned, or sold.")
    format: ItemFormat | None = Field(None, description="Copy.")
    condition: Condition | None = Field(None, description="Copy.")
    completeness: Completeness | None = Field(None, description="Copy: complete = box and manual.")
    acquired_on: date | None = Field(None, description="Copy: when the person got it.")
    purchase_price: Decimal | None = Field(
        None, ge=0, lt=1_000_000, decimal_places=2, description="Copy: what it cost."
    )
    current_value: Decimal | None = Field(
        None, ge=0, lt=1_000_000, decimal_places=2, description="Copy: what it is worth."
    )
    copy_title: str | None = Field(
        None, max_length=300, description="Copy: a title for this copy only."
    )
    tags: Names = Field(None, description="Copy: all its tags, replacing the present ones.")
    notes: str | None = Field(
        None, max_length=5000, description="Copy: notes, replacing the present ones."
    )
    # The person's own, whatever their role: no part of the catalog or the library.
    play_status: PlayStatus | None = Field(
        None,
        description=(
            "Own: how far the person is with the game on a platform they have it on; "
            "unplayed takes the entry back."
        ),
    )
    finished_on: date | None = Field(
        None, description="Own: the day they finished it – with play_status finished."
    )
    completed_100_percent: bool | None = Field(
        None, description="Own: finished with everything done – with play_status finished."
    )
    my_rating: int | None = Field(
        None,
        ge=LOWEST,
        le=HIGHEST,
        description="Own: the person's rating of the game, whatever the platform or edition.",
    )


class ListValues(ToolInput):
    genres: Names = None
    developers: Names = None
    series: Names = None
    franchises: Names = None
    modes: Names = None
    perspectives: Names = None
    release_developers: Names = None
    tags: Names = None


class ChangeInput(ToolInput):
    game_ids: list[UUID] | None = Field(
        None, max_length=100, description="The games, by id from search_games."
    )
    matching: GameFilters | None = Field(
        None,
        description=(
            "Instead of game_ids: every game these filters find (as in search_games), with "
            "all their copies – for changes to many games at once."
        ),
    )
    platforms: list[str] | None = Field(
        None, description="Only the copies and releases on these platforms."
    )
    copy_ids: list[UUID] | None = Field(
        None, max_length=100, description="Only these copies (copy_id from get_game)."
    )
    all_copies: bool = Field(
        False,
        description=(
            "Every copy and release of the games. Only when the person means all of them; "
            "otherwise a game with several is asked about."
        ),
    )
    set: NewValues | None = Field(None, description="New values. Leave out what stays.")
    add: ListValues | None = Field(None, description="Names to add to those already there.")
    remove: ListValues | None = Field(None, description="Names to take away.")
    clear: list[Clearable] | None = Field(None, description="Fields to empty.")


# What a view proposed by a model may filter, sort and group by: everything but people,
# places, loans, money and notes – the tools say nothing about those, and a filter that
# is taken or refused would.
PRIVATE_OBJECTS = ("owner.", "location.", "loan.")
PRIVATE_FIELDS = {
    "copy.notes", "copy.price", "copy.value", "copy.valued", "copy.acquired", "copy.sold",
    "copy.sold_price",
}  # fmt: skip


def open_fields(keys: Iterable[str]) -> list[str]:
    return sorted(
        key for key in keys if not key.startswith(PRIVATE_OBJECTS) and key not in PRIVATE_FIELDS
    )


FILTER_FIELDS = open_fields(KNOWN)
ViewOp = Literal[
    "one_of", "none_of", "contains", "not_contains", "at_least", "at_most", "present", "empty"
]


class ViewFilter(ToolInput):
    field: str = Field(description="One of: " + ", ".join(FILTER_FIELDS) + ".")
    op: ViewOp = Field(
        description=(
            "one_of / none_of: any / none of the names in values, as list_values gives "
            "them (genres, platforms, a status like finished, a region like jp). contains "
            "/ not_contains: text in it, * for any text. at_least / at_most: a number, "
            "hours, a score, a year, or a date as YYYY-MM-DD. present / empty: whether "
            "anything is recorded."
        )
    )
    values: list[Annotated[str, Field(max_length=200)]] = Field(default_factory=list, max_length=30)


class ViewInput(ToolInput):
    name: str = Field(min_length=1, max_length=200, description="What the view is called.")
    filters: list[ViewFilter] = Field(default_factory=list, max_length=20)
    match: Literal["all", "any"] = Field(
        "all", description="Whether all filters must hold or any one of them."
    )
    sort: list[str] | None = Field(
        None,
        max_length=5,
        description=(
            'Up to five fields, "-" before one for descending: ["-game.critic_score", '
            '"game.title"]. Default: by title.'
        ),
    )
    group_by: list[str] | None = Field(
        None,
        max_length=4,
        description='Folders the view sorts the games into, e.g. ["platform.name"].',
    )
    layout: Layout | None = Field(None, description="grid (covers), list or table.")


class ProposeChangesInput(InLibrary):
    changes: list[ChangeInput] = Field(default_factory=list, max_length=30)
    view: ViewInput | None = Field(
        None,
        description=(
            "A saved view to add for the person: the games a set of filters finds, sorted "
            "and grouped, kept in the sidebar under its name. For 'make me a view of …'. "
            "It is the person's own and changes no game."
        ),
    )
    new_names: list[str] | None = Field(
        None,
        max_length=30,
        description=(
            "Companies, people, places … that don't exist yet and the person agreed to add. "
            "Never put a name here without having asked."
        ),
    )
    replaces: UUID | None = Field(
        None, description="proposal_id of an earlier proposal this one corrects; it is dropped."
    )


class ChangeValueOut(Schema):
    name: str
    is_new: bool  # will be added (a company, person, place …)


class ChangeFieldOut(Schema):
    name: str
    old: list[ChangeValueOut]
    new: list[ChangeValueOut]


class ChangeEntryOut(Schema):
    id: UUID  # of the game, release or copy; made up for what is the person's own
    # play, rating: the person's own play status (on `platform`) and rating of the game
    level: Literal["work", "release", "item", "play", "rating"]
    work_id: UUID
    title: str
    platform: str  # these three "" for the game itself
    region: str
    edition: str
    cover_url: str | None
    cover_aspect: float | None
    badge: PlatformOut | None
    fields: list[ChangeFieldOut]


class ViewFilterOut(Schema):
    field: str  # a field key, as in the views' own filters
    op: str  # = != ~ !~ >= <= ? !?
    values: list[str]  # as the person reads them


class ProposedViewOut(Schema):
    """A saved view that would be added for the person."""

    name: str
    filters: list[ViewFilterOut]
    match: Literal["all", "any"]
    sort: list[str]
    group_by: list[str]
    layout: str
    count: int | None  # copies it shows right now; null once it is decided
    overview_id: UUID | None  # once it was added


class ChangeSetOut(Schema):
    id: UUID
    status: Literal["open", "applied", "discarded"]
    library: str
    library_id: UUID
    applied_at: datetime | None
    version: str  # what was shown; sent along when applying
    entries: list[ChangeEntryOut]
    view: ProposedViewOut | None


class ChangedGameOut(Schema):
    title: str
    cover_url: str | None
    cover_aspect: float | None


class ChangeSummaryOut(Schema):
    """A proposal in the list."""

    id: UUID
    status: Literal["open", "applied", "discarded"]
    library: str
    created_at: datetime
    applied_at: datetime | None
    total: int  # games, releases and copies it changes; 0 if all is as proposed by now
    fields: list[str]  # what is changed, by the fields' names
    games: list[ChangedGameOut]  # the first ones
    more_games: int
    view: str | None  # the name of a view it adds


class ChangeCountOut(Schema):
    count: int


class ApplyIn(Schema):
    version: str
    skip: list[UUID] = []  # entries the person unticked
    skip_view: bool = False  # … and the view
