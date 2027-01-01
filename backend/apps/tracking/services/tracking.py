from __future__ import annotations

from typing import Any
from uuid import UUID

from django.db import IntegrityError, transaction
from django.db.models import Q, QuerySet
from django.utils import timezone
from django.utils.translation import gettext as _
from ninja.errors import HttpError

from apps.accounts.models import User
from apps.catalog.models import Release
from apps.collection.models import Item, ItemStatus, Library
from apps.collection.schemas import ItemIn
from apps.collection.services.access import get_library, visible_libraries
from apps.collection.services.items import create_item

from ..models import WishlistEntry, WishStatus
from ..schemas import TakeOverIn, TrackingIn, TrackingPatch
from ..selectors import Entry, entries_of
from ..selectors.entries import SHARED, moment


def visible_trackings(user: User) -> QuerySet[WishlistEntry]:
    """Own entries plus those aimed at a library the user can see."""
    return WishlistEntry.objects.filter(
        Q(user=user) | Q(library__in=visible_libraries(user))
    ).distinct()


def owned_in(user: User, release_ids: list[UUID]) -> dict[UUID, list[Library]]:
    """Per release: the libraries the user can see that already own a copy of it."""
    result: dict[UUID, list[Library]] = {}
    items = (
        Item.objects.filter(
            release_id__in=release_ids,
            status=ItemStatus.OWNED,
            library__in=visible_libraries(user),
        )
        .select_related("library")
        .order_by("library__name")
    )
    for item in items:
        libraries = result.setdefault(item.release_id, [])
        if item.library not in libraries:
            libraries.append(item.library)
    return result


def _target(user: User, library_id: UUID | None) -> Library | None:
    """Showing an entry to a library's members takes editing rights there."""
    return get_library(user, library_id, need="editor") if library_id else None


def _release(pk: UUID) -> Release:
    release = Release.objects.filter(pk=pk).first()
    if release is None:
        raise HttpError(400, _("Unknown release."))
    return release


def _insert(user: User, release: Release, values: dict[str, Any]) -> WishlistEntry:
    try:
        with transaction.atomic():
            return WishlistEntry.objects.create(user=user, release=release, **values)
    except IntegrityError as exc:
        raise HttpError(409, _("This game is already on your wishlist.")) from exc


@transaction.atomic
def create_tracking(user: User, data: TrackingIn) -> WishlistEntry:
    """A wish for a game that is wished for already, coming out at the same time, joins that
    entry: what it says is added there, the rest is taken from it."""
    release = _release(data.release_id)
    library = _target(user, data.library_id)
    given: dict[str, Any] = data.model_dump(exclude={"release_id", "library_id"})
    created = _insert(user, release, {**given, "library": library})
    entry = _same_wish(created)
    if entry is None:
        return created
    values = {name: getattr(entry.lead, name) for name in SHARED}
    for name in ("shop", "price", "ordered_on"):
        values[name] = given[name] or values[name]
    values["library_id"] = values["library_id"] or created.library_id
    values["notes"] = "\n".join(filter(None, (values["notes"], given["notes"])))
    for row in (*entry.rows, created):
        _set(row, values)
    return created


def _same_wish(created: WishlistEntry) -> Entry | None:
    if created.status != WishStatus.WATCHING:
        return None
    others = (
        WishlistEntry.objects.filter(
            user=created.user, status=created.status, release__work=created.release.work_id
        )
        .exclude(pk=created.pk)
        .select_related("release")
    )
    when = moment(created.release)
    return next((e for e in entries_of(others) if moment(e.release) == when), None)


def _set(tracking: WishlistEntry, values: dict[str, Any]) -> None:
    for name, value in values.items():
        setattr(tracking, name, value)
    tracking.save()


@transaction.atomic
def update_entry(entry: Entry, data: TrackingPatch) -> WishlistEntry:
    """Change an entry, all its platforms or – with `release_id` – only one, which then leaves
    it. Ordering or buying is always one platform's. Returns one that was changed."""
    fields = data.model_dump(exclude_unset=True)
    release_id, release_ids = fields.pop("release_id", None), fields.pop("release_ids", None)
    if "library_id" in fields:
        fields["library"] = _target(entry.user, fields.pop("library_id"))
    # Only these may be cleared with null.
    clearable = ("price", "ordered_on", "library")
    fields = {k: v for k, v in fields.items() if v is not None or k in clearable}
    if release_ids is not None and release_id is None:
        entry = _with_platforms(entry, release_ids)
    rows = [platform_of(entry, release_id)] if release_id else entry.rows
    if len(rows) > 1 and fields.get("status", entry.status) != WishStatus.WATCHING:
        raise HttpError(400, _("Choose the platform."))
    for row in rows:
        _set(row, fields)
    return rows[0]


def platform_of(entry: Entry, release_id: UUID | None) -> WishlistEntry:
    """The one platform of an entry that is meant."""
    rows = [row for row in entry.rows if release_id in (None, row.release_id)]
    if len(rows) != 1:
        raise HttpError(400, _("Choose the platform."))
    return rows[0]


def _with_platforms(entry: Entry, release_ids: list[UUID]) -> Entry:
    """The entry for exactly these releases of its game."""
    game = Release.objects.filter(work=entry.release.work_id)
    wanted = {release.pk: release for release in game.filter(pk__in=release_ids)}
    if not wanted or len(wanted) != len(set(release_ids)):
        raise HttpError(400, _("Unknown release."))
    kept = [row for row in entry.rows if row.release_id in wanted]
    values = {name: getattr(entry.lead, name) for name in ("status", *SHARED)}
    present = {row.release_id for row in entry.rows}
    added = [_insert(entry.user, r, values) for pk, r in wanted.items() if pk not in present]
    for row in entry.rows:
        if row.release_id not in wanted:
            row.delete()
    return Entry(kept + added)


@transaction.atomic
def take_over(entry: Entry, user: User, data: TakeOverIn) -> Item:
    """Turn the entry – one platform of it – into a copy in a library and remove it."""
    tracking = platform_of(entry, data.release_id)
    library = get_library(user, data.library_id, need="editor")
    item = create_item(
        library,
        ItemIn(
            release_id=tracking.release_id,
            format=data.format,
            condition=data.condition,
            completeness=data.completeness,
            location_id=data.location_id,
            owner_id=data.owner_id,
            acquired_on=data.acquired_on or tracking.ordered_on or timezone.localdate(),
            purchase_price=tracking.price,
            notes="\n".join(n for n in (tracking.notes, data.notes) if n),
        ),
    )
    tracking.delete()
    return item
