from uuid import UUID

from django.db.models import QuerySet
from django.http import HttpRequest
from django.shortcuts import get_object_or_404
from ninja import Router, Status

from apps.accounts.api.auth import current_user
from apps.accounts.models import User
from apps.collection.schemas import ItemOut
from apps.collection.selectors.items import get_item
from apps.core.api.errors import ErrorOut

from ..models import WishlistEntry
from ..schemas import TakeOverIn, TrackingIn, TrackingOut, TrackingPatch
from ..selectors import Entry, entries_of, entry_with
from ..services import tracking as service

router = Router(tags=["tracking"])
ERRORS = {400: ErrorOut, 403: ErrorOut, 404: ErrorOut, 409: ErrorOut}


def trackings() -> QuerySet[WishlistEntry]:
    return WishlistEntry.objects.select_related(
        "user", "library", "release__work", "release__platform__manufacturer", "release__publisher"
    ).prefetch_related(
        "release__work__genres",
        "release__work__developers",
        "release__developers",
        "release__work__series",
        "release__work__franchises",
        "release__barcodes",
    )


def mark(entries: list[Entry], user: User) -> list[Entry]:
    """The entries as this person sees them (one query for all)."""
    owned = service.owned_in(user, [r.pk for entry in entries for r in entry.releases])
    for entry in entries:
        entry.is_mine = entry.user.pk == user.pk
        entry.private = not entry.is_mine
        libraries = {lib.pk: lib for r in entry.releases for lib in owned.get(r.pk, [])}
        entry.owned_in = sorted(libraries.values(), key=lambda lib: lib.name)
    return entries


def find(user: User, tracking_id: UUID, *, mine: bool = False) -> Entry:
    """The entry, by the id of any of its platforms."""
    visible = service.visible_trackings(user)
    row = get_object_or_404(visible.filter(user=user) if mine else visible, pk=tracking_id)
    same_game = visible.filter(user=row.user_id, release__work=row.release.work_id)
    entry = entry_with(trackings().filter(pk__in=same_game.values("pk")), row.pk)
    assert entry is not None  # noqa: S101 - the row is among them
    return mark([entry], user)[0]


@router.get("", response=list[TrackingOut])
def list_trackings(
    request: HttpRequest,
    mine: bool = False,
    work: UUID | None = None,
    library: UUID | None = None,
) -> list[Entry]:
    """Own entries and those aimed at libraries you can see, by release date."""
    user = current_user(request)
    queryset = trackings().filter(pk__in=service.visible_trackings(user).values("pk"))
    if mine:
        queryset = queryset.filter(user=user)
    if work is not None:
        queryset = queryset.filter(release__work_id=work)
    if library is not None:
        queryset = queryset.filter(library_id=library)
    return mark(entries_of(queryset), user)


@router.post("", response={201: TrackingOut, **ERRORS})
def create_tracking(request: HttpRequest, payload: TrackingIn) -> Status[Entry]:
    user = current_user(request)
    tracking = service.create_tracking(user, payload)
    return Status(201, find(user, tracking.pk))


@router.get("{tracking_id}", response={200: TrackingOut, **ERRORS})
def get_tracking(request: HttpRequest, tracking_id: UUID) -> Entry:
    return find(current_user(request), tracking_id)


@router.patch("{tracking_id}", response={200: TrackingOut, **ERRORS})
def update_tracking(request: HttpRequest, tracking_id: UUID, payload: TrackingPatch) -> Entry:
    user = current_user(request)
    changed = service.update_entry(find(user, tracking_id, mine=True), payload)
    return find(user, changed.pk)


@router.delete("{tracking_id}", response={204: None, **ERRORS})
def delete_tracking(request: HttpRequest, tracking_id: UUID) -> Status[None]:
    """The whole entry, with every platform."""
    for row in find(current_user(request), tracking_id, mine=True).rows:
        row.delete()
    return Status(204, None)


@router.post("{tracking_id}/take-over", response={201: ItemOut, **ERRORS})
def take_over(request: HttpRequest, tracking_id: UUID, payload: TakeOverIn) -> Status[object]:
    """The game arrived: it becomes a copy in the chosen library."""
    user = current_user(request)
    item = service.take_over(find(user, tracking_id, mine=True), user, payload)
    return Status(201, get_item(item.library, user, item.pk))
