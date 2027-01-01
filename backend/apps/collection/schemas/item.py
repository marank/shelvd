from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from ninja import Schema

from apps.catalog.schemas import ReleaseOut
from apps.core.api.money import Price, Worth
from apps.play.models import PlayStatus
from apps.play.selectors.states import Played

from ..models import (
    Completeness,
    Condition,
    Item,
    ItemFormat,
    ItemStatus,
    ViewerLoans,
)
from ..selectors.grouping import active_loan
from .loan import LoanRef
from .location import LocationRef
from .person import PersonRef


class PlayedOut(Schema):
    """How far the person asking is with the game: on this copy's platform, and on any."""

    status: PlayStatus
    completed: bool  # 100 %
    finished_on: date | None
    anywhere: PlayStatus
    rating: int | None  # the person's own, 1–10


class ItemOut(Schema):
    id: UUID
    library_id: UUID
    # Effective title and cover: the library's override, else the catalog's.
    title: str
    cover_url: str | None
    cover_aspect: float | None
    title_override: str  # the copy's own, "" = as the release
    has_cover_override: bool
    # The release as this copy shows it (its own title and cover where it has them) …
    release: ReleaseOut
    # … and which of them differ from the catalog: title, cover.
    overrides: list[str]
    format: ItemFormat
    status: ItemStatus
    condition: Condition | None
    completeness: Completeness | None
    location: LocationRef | None
    owner: PersonRef | None
    acquired_on: date | None
    purchase_price: Decimal | None
    current_value: Decimal | None
    valued_on: date | None  # when it was worth that
    sold_on: date | None
    sold_price: Decimal | None
    tags: list[str]
    notes: str
    remarks: dict[str, str]  # more about this copy alone, by language
    active_loan: LoanRef | None
    played: PlayedOut
    created_at: datetime

    @staticmethod
    def resolve_title(obj: Item) -> str:
        return obj.display_title

    @staticmethod
    def resolve_tags(obj: Item) -> list[str]:
        return sorted(tag.name for tag in obj.tags.all())

    @staticmethod
    def resolve_title_override(obj: Item) -> str:
        return obj.title

    @staticmethod
    def resolve_has_cover_override(obj: Item) -> bool:
        return bool(obj.cover)

    @staticmethod
    def resolve_release(obj: Item) -> Any:
        return obj.shown

    @staticmethod
    def resolve_condition(obj: Item) -> str | None:
        return obj.condition or None

    @staticmethod
    def resolve_completeness(obj: Item) -> str | None:
        return obj.completeness or None

    @staticmethod
    def resolve_played(obj: Item) -> Played:
        return obj.played or Played()

    @staticmethod
    def resolve_active_loan(obj: Item) -> object | None:
        """For viewers as the library allows: nothing, or only that it is lent."""
        loan = active_loan(obj)
        shown = getattr(obj, "loan_visibility", "all")
        if loan is None or shown == "all":
            return loan
        if shown == ViewerLoans.STATUS:
            return {"id": loan.pk, "borrower": None, "lent_on": None, "due_on": None}
        return None


class PublicItemOut(Schema):
    """What a public link shows: no prices, notes, people or places."""

    id: UUID
    title: str
    cover_url: str | None
    cover_aspect: float | None
    release: ReleaseOut
    format: ItemFormat
    status: ItemStatus
    completeness: Completeness | None

    @staticmethod
    def resolve_title(obj: Item) -> str:
        return obj.display_title

    @staticmethod
    def resolve_release(obj: Item) -> Any:
        return obj.shown

    @staticmethod
    def resolve_completeness(obj: Item) -> str | None:
        return obj.completeness or None


class ItemIn(Schema):
    release_id: UUID
    format: ItemFormat = ItemFormat.PHYSICAL
    status: ItemStatus = ItemStatus.OWNED
    condition: Condition | None = None
    completeness: Completeness | None = None
    location_id: UUID | None = None
    owner_id: UUID | None = None
    acquired_on: date | None = None
    purchase_price: Price | None = None
    current_value: Worth | None = None
    valued_on: date | None = None  # left out: today, with a new value
    sold_on: date | None = None
    sold_price: Worth | None = None
    tags: list[str] = []
    notes: str = ""
    title_override: str = ""


class ItemPatch(Schema):
    release_id: UUID | None = None
    format: ItemFormat | None = None
    status: ItemStatus | None = None
    condition: Condition | None = None
    completeness: Completeness | None = None
    location_id: UUID | None = None
    owner_id: UUID | None = None
    acquired_on: date | None = None
    purchase_price: Price | None = None
    current_value: Worth | None = None
    valued_on: date | None = None  # left out: today, with a new value
    sold_on: date | None = None
    sold_price: Worth | None = None
    tags: list[str] | None = None
    notes: str | None = None
    # "" shows the release's title again.
    title_override: str | None = None
    # By language; one left out stays, an empty one removes it.
    remarks: dict[str, str] | None = None
