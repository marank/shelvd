"""The person's wishlist: reading it, adding to it and keeping its entries up to date.

The only thing a tool changes by itself: it is the person's alone, in no library, and
nothing but their own entry is touched – never what the catalog says about a game. A game
the catalog doesn't have yet is brought in from a source, or entered by hand if none knows
it, as when adding one in the app.
Shop, price, day of the order and notes can be set, but are never told.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal
from typing import Any
from uuid import UUID

from django.core.exceptions import ObjectDoesNotExist
from django.db.models import Model, Q, QuerySet
from ninja.errors import HttpError

from apps.catalog.models import DatePrecision, Platform, Region, Release
from apps.catalog.schemas import ReleaseIn
from apps.catalog.services.releases import create_release
from apps.collection.services.access import can_contribute
from apps.providers.services import importer, lookup
from apps.tracking.models import WishlistEntry, WishStatus
from apps.tracking.schemas import TrackingIn, TrackingPatch
from apps.tracking.selectors import Entry, entries_of, entry_with
from apps.tracking.services import tracking as service

from ...schemas import AddToWishlistInput, ListUpcomingInput, UpdateWishlistInput
from ..changes.fields import read_period
from ..changes.names import key
from .base import MAX_ENTRIES, Context, ToolError, elsewhere, owned_works

MAX_OPTIONS = 12
MAX_NAMES = 6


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
    also: tuple[str, ...] = ()  # other names a source has for the game


def _wishes(ctx: Context) -> QuerySet[WishlistEntry]:
    rows = WishlistEntry.objects.filter(user=ctx.user).select_related(
        "user", "release__work", "release__platform"
    )
    return rows.exclude(elsewhere(ctx, "library")) if ctx.narrowed else rows


def _told(entry: Entry, owned: set[UUID]) -> dict[str, Any]:
    release = entry.release
    return {
        "entry_id": str(entry.id),
        "id": str(release.work_id),
        "title": release.work.title,
        "platform": release.platform.name,
        # All it is wanted for; the fields beside it are the first one's.
        "platforms": [r.platform.name for r in entry.releases],
        "region": release.region,
        "edition": release.edition or None,
        # The first day of the period; the precision says how long that is.
        "release_date": release.release_date.isoformat() if release.release_date else None,
        "release_date_precision": release.release_precision,
        "is_released": release.is_released,
        "status": entry.status,
        "in_collection": release.work_id in owned,
    }


def list_upcoming(ctx: Context, q: ListUpcomingInput) -> dict[str, Any]:
    entries = entries_of(_wishes(ctx))
    shown = [entry for entry in entries if q.include_released or not entry.release.is_released]
    owned = owned_works(ctx.libraries)
    return {"total": len(shown), "entries": [_told(entry, owned) for entry in shown[:MAX_ENTRIES]]}


def _wanted(ctx: Context, q: AddToWishlistInput) -> Release | dict[str, Any]:
    """The release that is wished for, or what to ask first."""
    region = q.region.value if q.region else None
    if q.enter_by_hand:
        return _entered(ctx, q, region or Region.PAL)
    if q.release_date:
        raise ToolError("release_date is only for a game entered by hand (enter_by_hand).")
    if q.choice:
        return _chosen(ctx, q.choice, region)
    platform = _platform(q.platform)
    options, answered = _options(ctx, q.title, platform, region)
    if not options:
        return _not_found(ctx, q.title, platform, answered)
    fitting = _fitting(options, q.title)
    if len(fitting) != 1:
        return _ask(fitting or options)
    return _chosen(ctx, fitting[0].choice, region)


def add_to_wishlist(ctx: Context, q: AddToWishlistInput) -> dict[str, Any]:
    release = _wanted(ctx, q)
    if isinstance(release, dict):
        return release
    present = _wishes(ctx).filter(release=release).first()
    if present is not None:
        raise ToolError(
            f'"{release.work.title}" is on the wishlist for {release.platform.name} already '
            f"(entry_id {present.pk}, status "
            f"{present.status}). Use update_wishlist to change that entry."
        )
    data = TrackingIn(
        release_id=release.pk,
        status=q.status,
        shop=q.shop or "",
        price=_money(q.price),
        ordered_on=q.ordered_on,
        notes=q.note or "",
    )
    try:
        created = service.create_tracking(ctx.user, data)
    except HttpError as exc:
        raise ToolError(str(exc)) from exc
    return {"added": True, "entry": _now(ctx, created)}


def _now(ctx: Context, row: WishlistEntry) -> dict[str, Any]:
    """The entry this one is part of now."""
    # A narrowed access may have added to an entry tied to a library it may not see.
    entry = entry_with(_wishes(ctx), row.pk) or Entry([row])
    return _told(entry, owned_works(ctx.libraries))


def update_wishlist(ctx: Context, q: UpdateWishlistInput) -> dict[str, Any]:
    entry = entry_with(_wishes(ctx), q.entry_id)
    if entry is None:
        raise ToolError("There is no such entry. list_upcoming gives each entry's entry_id.")
    given: dict[str, Any] = {
        "status": q.status,
        "shop": q.shop or None,
        "price": _money(q.price),
        "ordered_on": q.ordered_on,
    }
    fields = {name: value for name, value in given.items() if value is not None}
    both = sorted(fields.keys() & set(q.clear))
    if both:
        raise ToolError(f"Either set or clear {', '.join(both)}, not both.")
    fields |= {name: "" if name == "shop" else None for name in q.clear}
    if q.add_note:
        # Added below what is there: the model can't know what it would replace.
        fields["notes"] = "\n".join(filter(None, (entry.notes, q.add_note)))
    if not fields:
        raise ToolError("Nothing to change was given.")
    changed = service.update_entry(entry, TrackingPatch(**fields, **_one_platform(entry, q)))
    return {"changed": sorted(fields), "entry": _now(ctx, changed)}


def _one_platform(entry: Entry, q: UpdateWishlistInput) -> dict[str, Any]:
    """The platform the change is about, where it is about one."""
    names = ", ".join(release.platform.name for release in entry.releases)
    if q.platform:
        wanted = _platform(q.platform)
        fitting = [r for r in entry.releases if r.platform == wanted]
        if len(fitting) != 1:
            raise ToolError(f'"{q.platform}" doesn\'t name one version of the entry: {names}.')
        return {"release_id": fitting[0].pk}
    if len(entry.rows) > 1 and q.status not in (None, WishStatus.WATCHING):
        raise ToolError(f"For which platform – {names}? Ask the person if they didn't say.")
    return {}


def _money(value: float | None) -> Decimal | None:
    return None if value is None else Decimal(f"{value:.2f}")


def _platform(name: str | None) -> Platform | None:
    if not name:
        return None
    platforms = list(Platform.objects.order_by("name"))
    hits = [p for p in platforms if key(name) in (key(p.name), key(p.short_name))]
    if len(hits) != 1:
        names = ", ".join(p.name for p in platforms)
        raise ToolError(f'No platform is called "{name}". There are: {names}.')
    return hits[0]


def _options(
    ctx: Context, title: str, platform: Platform | None, region: str | None
) -> tuple[list[Option], bool]:
    """What the catalog and – for those who may add games – the sources have by that title,
    and whether the sources answered."""
    options = _in_catalog(title, platform, region)
    if not can_contribute(ctx.user):
        return options, True
    found = lookup.search(title, platform)
    also = {str(c.work_id): tuple(c.record.other_names) for c in found.candidates if c.work_id}
    options = [replace(option, also=also.get(option.game, ())) for option in options]
    return options + _offered(found.candidates, options), not found.errors


def _not_found(
    ctx: Context, title: str, platform: Platform | None, answered: bool
) -> dict[str, Any]:
    where = f" for {platform.name}" if platform else ""
    if not can_contribute(ctx.user):
        raise ToolError(
            f'The catalog has no game "{title}"{where}, and the person may not add games to it.'
        )
    if not answered:
        raise ToolError(
            f'The catalog has no game "{title}"{where}, and the online search did not answer. '
            "Try again later, or with enter_by_hand if the person doesn't want to wait."
        )
    # On other platforms, also under a longer name: the model or the person knows which it is.
    told = _ask(_in_catalog(title, None, None))
    told["next"] = (
        f'Nothing was added yet: no source knows "{title}"{where}. If title and platform are '
        "what the person said, call again with enter_by_hand – with release_date if they gave "
        "one, and with the choice of an option below if it is that very game on another "
        "platform, not just one named alike. "
        "If the title may be misspelled, ask them first."
    )
    return told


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
    """What the sources have beyond that: no game twice for one platform. A special edition
    in the catalog doesn't stand for the game: the usual one is still offered."""
    known = {(option.game, option.platform.pk) for option in present if not option.edition}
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
                also=tuple(record.other_names),
            )
        )
    return options


def _fitting(options: list[Option], title: str) -> list[Option]:
    """Those the title names for sure. Of one game's releases for one platform the usual
    one is meant, the European if there is one; a special edition is never just assumed.
    A game no longer called that is found by its other names."""
    wanted = key(title)
    exact = [option for option in options if key(option.title) == wanted] or [
        option for option in options if wanted in map(key, option.also)
    ]
    if len({(option.game, option.platform.pk) for option in exact}) != 1:
        return exact
    plain = [option for option in exact if not option.edition]
    if not plain:
        return []
    return [option for option in plain if option.region in (None, Region.PAL)] or plain


def _ask(options: Iterable[Option]) -> dict[str, Any]:
    listed = [
        {
            "choice": option.choice,
            "title": option.title,
            "also_called": list(option.also[:MAX_NAMES]),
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
        "call again with its choice; otherwise ask them. If it is none of these, call again with "
        "enter_by_hand.",
        "options": listed[:MAX_OPTIONS],
        "more": max(len(listed) - MAX_OPTIONS, 0),
    }


def _entered(ctx: Context, q: AddToWishlistInput, region: str) -> Release:
    """A game as the person describes it, waiting for review unless an admin entered it.
    Entered before – by title, platform and region –, it is that one."""
    if not can_contribute(ctx.user):
        raise ToolError("The person may not add games the catalog doesn't have yet.")
    platform = _platform(q.platform)
    if platform is None:
        raise ToolError("For which platform? Ask the person if they didn't say.")
    period = _period(q.release_date)
    # The same game on another platform: only as it was chosen, since different games share
    # a title.
    game = _in_the_catalog(q.choice).work if q.choice else None
    title = game.title if game else q.title
    present = Release.objects.filter(platform=platform, region=region, edition="")
    present = present.filter(work=game) if game else present.filter(work__title__iexact=title)
    if found := present.select_related("work", "platform").order_by("sort_date", "pk").first():
        return found
    data = ReleaseIn(
        title=title,
        platform_id=platform.pk,
        region=Region(region),
        work_id=game.pk if game else None,
    )
    if period:
        data.release_precision, data.release_date = DatePrecision(period[0]), period[1]
    return create_release(data, ctx.user)


def _chosen(ctx: Context, choice: str, region: str | None) -> Release:
    """The release a choice names, brought into the catalog if it isn't there yet."""
    kind, _colon, rest = choice.partition(":")
    if kind == "release":
        return _in_the_catalog(choice)
    external_id, _colon, platform_id = rest.rpartition(":")
    platform = _named(Platform.objects.all(), platform_id if external_id else "")
    if not can_contribute(ctx.user):
        raise ToolError("The person may not add games the catalog doesn't have yet.")
    try:
        return importer.bring_in(ctx.user, kind, external_id, platform, region or Region.PAL)
    except HttpError as exc:
        raise ToolError(str(exc)) from exc


def _in_the_catalog(choice: str) -> Release:
    releases = Release.objects.select_related("work", "platform")
    return _named(releases, choice.removeprefix("release:"))


def _period(text: str | None) -> tuple[str, date | None] | None:
    try:
        return read_period(text) if text else None
    except ValueError as exc:
        raise ToolError(
            f'release_date: "{text}" is not a date; write 2017-04-28, 2017-04, 2017-Q2, '
            "2017-H1, 2017 or tba."
        ) from exc


def _named[M: Model](entries: QuerySet[M], pk: str) -> M:
    """The entry a part of a choice names."""
    try:
        return entries.get(pk=UUID(pk))
    except (ValueError, ObjectDoesNotExist) as exc:
        raise ToolError("There is no such choice. Call without one to get the options.") from exc
