"""The person's wishlist: reading it, adding to it and keeping its entries up to date.

The only thing a tool changes by itself: it is the person's alone, in no library, and
nothing but their own entry is touched – never what the catalog says about a game. A game
the catalog doesn't have yet is brought in from a source, as when adding one in the app.
Shop, price, day of the order and notes can be set, but are never told.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal
from typing import Any
from uuid import UUID

from django.core.exceptions import ObjectDoesNotExist
from django.db.models import Model, Q, QuerySet
from ninja.errors import HttpError

from apps.catalog.models import Platform, Region, Release
from apps.collection.services.access import can_contribute
from apps.providers.services import importer, lookup
from apps.tracking.models import Tracking
from apps.tracking.schemas import TrackingIn, TrackingPatch
from apps.tracking.services import tracking as service

from ...schemas import AddToWishlistInput, ListUpcomingInput, UpdateWishlistInput
from ..changes.names import key
from .base import MAX_ENTRIES, Context, ToolError, elsewhere, owned_works

MAX_OPTIONS = 12


@dataclass(frozen=True)
class Option:
    """Something a wish can be for: a release of the catalog, or one a source offers."""

    choice: str  # names it in a later call
    game: str  # the same for every option of one game
    title: str
    platform: Platform
    region: str | None = None
    edition: str = ""
    year: int | None = None


def _entries(ctx: Context) -> QuerySet[Tracking]:
    entries = (
        Tracking.objects.filter(user=ctx.user)
        .select_related("release__work", "release__platform")
        .order_by("release__sort_date", "created_at")
    )
    return entries.exclude(elsewhere(ctx, "library")) if ctx.narrowed else entries


def _told(entry: Tracking, owned: set[UUID]) -> dict[str, Any]:
    release = entry.release
    return {
        "entry_id": str(entry.pk),
        "id": str(release.work_id),
        "title": release.work.title,
        "platform": release.platform.name,
        "edition": release.edition or None,
        # The first day of the period; the precision says how long that is.
        "release_date": release.release_date.isoformat() if release.release_date else None,
        "release_date_precision": release.release_precision,
        "is_released": release.is_released,
        "status": entry.status,
        "in_collection": release.work_id in owned,
    }


def list_upcoming(ctx: Context, q: ListUpcomingInput) -> dict[str, Any]:
    entries = _entries(ctx)
    shown = [entry for entry in entries if q.include_released or not entry.release.is_released]
    owned = owned_works(ctx.libraries)
    return {"total": len(shown), "entries": [_told(entry, owned) for entry in shown[:MAX_ENTRIES]]}


def add_to_wishlist(ctx: Context, q: AddToWishlistInput) -> dict[str, Any]:
    region = q.region.value if q.region else None
    if q.choice:
        release = _chosen(ctx, q.choice, region)
    else:
        options = _options(ctx, q.title, _platform(q.platform), region)
        fitting = _fitting(options, q.title)
        if len(fitting) != 1:
            return _ask(fitting or options)
        release = _chosen(ctx, fitting[0].choice, region)
    present = _entries(ctx).filter(release=release).first()
    if present is not None:
        raise ToolError(
            f'"{release.work.title}" is on the wishlist already (entry_id {present.pk}, status '
            f"{present.status}). Use update_wishlist to change that entry."
        )
    data = TrackingIn(
        release_id=release.pk,
        status=q.status,
        shop=(q.shop or "").strip(),
        price=_money(q.price),
        ordered_on=q.ordered_on,
        notes=(q.note or "").strip(),
    )
    try:
        created = service.create_tracking(ctx.user, data)
    except HttpError as exc:
        raise ToolError(str(exc)) from exc
    entry = _entries(ctx).get(pk=created.pk)
    return {"added": True, "entry": _told(entry, owned_works(ctx.libraries))}


def update_wishlist(ctx: Context, q: UpdateWishlistInput) -> dict[str, Any]:
    entry = _entries(ctx).filter(pk=q.entry_id).first()
    if entry is None:
        raise ToolError("There is no such entry. list_upcoming gives each entry's entry_id.")
    given: dict[str, Any] = {
        "status": q.status,
        "shop": q.shop.strip() if q.shop else None,
        "price": _money(q.price),
        "ordered_on": q.ordered_on,
    }
    fields = {name: value for name, value in given.items() if value is not None}
    both = sorted(fields.keys() & set(q.clear))
    if both:
        raise ToolError(f"Either set or clear {', '.join(both)}, not both.")
    fields |= {name: "" if name == "shop" else None for name in q.clear}
    if q.add_note and q.add_note.strip():
        # Added below what is there: the model can't know what it would replace.
        fields["notes"] = "\n".join(filter(None, (entry.notes, q.add_note.strip())))
    if not fields:
        raise ToolError("Nothing to change was given.")
    service.update_tracking(entry, TrackingPatch(**fields))
    return {
        "changed": sorted(fields),
        "entry": _told(entry, owned_works(ctx.libraries)),
    }


def _money(value: float | None) -> Decimal | None:
    return None if value is None else Decimal(f"{value:.2f}")


def _platform(name: str | None) -> Platform | None:
    if name is None:
        return None
    platforms = list(Platform.objects.order_by("name"))
    hits = [p for p in platforms if key(name) in (key(p.name), key(p.short_name))]
    if len(hits) != 1:
        names = ", ".join(p.name for p in platforms)
        raise ToolError(f'No platform is called "{name}". There are: {names}.')
    return hits[0]


def _options(
    ctx: Context, title: str, platform: Platform | None, region: str | None
) -> list[Option]:
    """What the catalog and – for those who may add games – the sources have by that title."""
    options = _in_catalog(title, platform, region)
    answered = True
    if can_contribute(ctx.user):
        found = lookup.search(title, platform)
        answered = not found.errors
        options += _offered(found.candidates, options)
    if not options:
        where = f" for {platform.name}" if platform else ""
        why = "" if answered else " The online search did not answer; try again later."
        raise ToolError(
            f'No game "{title}"{where} was found.{why} Check the title with the person; one no '
            "source knows they can enter in shelvd themselves."
        )
    return options


def _in_catalog(title: str, platform: Platform | None, region: str | None) -> list[Option]:
    releases = Release.objects.select_related("work", "platform").order_by("sort_date", "pk")
    if platform:
        releases = releases.filter(platform=platform)
    if region:
        releases = releases.filter(region=region)
    for word in title.split():
        releases = releases.filter(Q(work__title__icontains=word) | Q(title__icontains=word))
    return [
        Option(
            choice=f"release:{release.pk}",
            game=str(release.work_id),
            title=release.work.title,
            platform=release.platform,
            region=release.region,
            edition=release.edition,
            year=release.release_date.year if release.release_date else None,
        )
        for release in releases[:50]
    ]


def _offered(candidates: Iterable[lookup.Candidate], present: list[Option]) -> list[Option]:
    """What the sources have beyond that: no game twice for one platform."""
    known = {(option.game, option.platform.pk) for option in present}
    options = []
    for candidate in candidates:
        record, platform = candidate.record, candidate.platform
        game = str(candidate.work_id or f"{record.provider}:{record.external_id}")
        if platform is None or (game, platform.pk) in known:
            continue
        known.add((game, platform.pk))
        released = record.release_date or record.first_release_date
        options.append(
            Option(
                choice=f"{record.provider}:{record.external_id}:{platform.pk}",
                game=game,
                title=record.title,
                platform=platform,
                year=released.year if released else None,
            )
        )
    return options


def _fitting(options: list[Option], title: str) -> list[Option]:
    """Those the title names for sure. Of one game's releases for one platform the usual
    one is meant: without a special edition, for Europe – as when adding it in the app."""
    exact = [option for option in options if key(option.title) == key(title)]
    if len({(option.game, option.platform.pk) for option in exact}) != 1:
        return exact
    for usual in (_plain_edition, _european):
        exact = [option for option in exact if usual(option)] or exact
    return exact


def _plain_edition(option: Option) -> bool:
    return not option.edition


def _european(option: Option) -> bool:
    return option.region in (None, Region.PAL)


def _ask(options: Iterable[Option]) -> dict[str, Any]:
    listed = [
        {
            "choice": option.choice,
            "title": option.title,
            "platform": option.platform.name,
            "region": option.region,
            "edition": option.edition or None,
            "year": option.year,
        }
        for option in options
    ]
    return {
        "added": False,
        "next": "Nothing was added yet. If what the person said settles which of these it is, "
        "call again with its choice; otherwise ask them.",
        "options": listed[:MAX_OPTIONS],
        "more": max(len(listed) - MAX_OPTIONS, 0),
    }


def _chosen(ctx: Context, choice: str, region: str | None) -> Release:
    """The release a choice names, brought into the catalog if it isn't there yet."""
    kind, _colon, rest = choice.partition(":")
    if kind == "release":
        return _named(Release.objects.select_related("work", "platform"), rest)
    external_id, _colon, platform_id = rest.rpartition(":")
    platform = _named(Platform.objects.all(), platform_id if external_id else "")
    if not can_contribute(ctx.user):
        raise ToolError("The person may not add games the catalog doesn't have yet.")
    try:
        return importer.bring_in(ctx.user, kind, external_id, platform, region or Region.PAL)
    except HttpError as exc:
        raise ToolError(str(exc)) from exc


def _named[M: Model](entries: QuerySet[M], pk: str) -> M:
    """The entry a part of a choice names."""
    try:
        return entries.get(pk=UUID(pk))
    except (ValueError, ObjectDoesNotExist) as exc:
        raise ToolError("There is no such choice. Call without one to get the options.") from exc
