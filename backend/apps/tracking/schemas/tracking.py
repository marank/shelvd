from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from ninja import Schema

from apps.catalog.schemas import ReleaseOut
from apps.collection.models import Completeness, Condition, ItemFormat
from apps.core.api.money import Price

from ..models import TrackingStatus
from ..selectors import Entry


class LibraryRef(Schema):
    id: UUID
    name: str


class TrackingOut(Schema):
    """One entry of the wishlist: a game, for one platform or several."""

    id: UUID
    release: ReleaseOut  # the first of them
    releases: list[ReleaseOut]
    status: TrackingStatus
    library: LibraryRef | None
    user: str
    is_mine: bool  # set per request by the API
    # Libraries you can see that already own a copy of one of them (set per request).
    owned_in: list[LibraryRef]
    shop: str
    price: Decimal | None
    ordered_on: date | None
    notes: str
    created_at: datetime

    @staticmethod
    def resolve_user(obj: Entry) -> str:
        return obj.user.get_username()


class TrackingIn(Schema):
    release_id: UUID
    status: TrackingStatus = TrackingStatus.WATCHING
    library_id: UUID | None = None
    shop: str = ""
    price: Price | None = None
    ordered_on: date | None = None
    notes: str = ""


class TrackingPatch(Schema):
    # Only this platform of the entry, which then stands by itself: needed to order or buy
    # one of several.
    release_id: UUID | None = None
    # The releases of the game the entry is for from now on.
    release_ids: list[UUID] | None = None
    status: TrackingStatus | None = None
    library_id: UUID | None = None
    shop: str | None = None
    price: Price | None = None
    ordered_on: date | None = None
    notes: str | None = None


class TakeOverIn(Schema):
    """The game arrived: create the copy in a library (price and date come along)."""

    library_id: UUID
    # Which platform arrived, if the entry is for several.
    release_id: UUID | None = None
    format: ItemFormat = ItemFormat.PHYSICAL
    condition: Condition | None = None
    completeness: Completeness | None = None
    location_id: UUID | None = None
    owner_id: UUID | None = None
    acquired_on: date | None = None
    notes: str = ""
