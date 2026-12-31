"""Dates taken from IGDB as an exact day although it only knows the year, the quarter or
the month: IGDB writes such a date as one day of the period, and for a while shelvd didn't
see that it stands for all of it. Only a date that is still exactly that day is corrected,
so what somebody entered stays."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from django.db import transaction

from apps.catalog.models import DatePrecision, Release, Work
from apps.catalog.models.dates import period

from ..sources.base import GameRecord
from ..sources.igdb import UPDATE_BATCH, IGDBSource
from .updates import KEY


@dataclass(frozen=True)
class Correction:
    entry: Work | Release
    was: date
    start: date
    precision: str


def _corrected(
    ours: tuple[date | None, str], theirs: tuple[date | None, str]
) -> tuple[date, date, str] | None:
    """(the wrong day, the right first day, its precision), if ours is IGDB's stand-in."""
    (current, present), (start, precision) = ours, theirs
    if current is None or present != DatePrecision.DAY or precision == DatePrecision.DAY:
        return None
    first, last = period(precision, start)
    # A month stands at its first day, a quarter and a year at their last.
    stand_in = first if precision == DatePrecision.MONTH else last
    return (current, first, precision) if first and current == stand_in else None


def _of_game(work: Work, records: list[GameRecord]) -> list[Correction]:
    found = []
    game = records[0]
    if fix := _corrected(
        (work.first_release_date, work.first_release_precision),
        (game.first_release_date, game.first_release_precision),
    ):
        found.append(Correction(work, *fix))
    by_platform = {r.platform_external_id: r for r in records if r.platform_external_id}
    for release in work.releases.all():
        record = by_platform.get(str(release.platform.external_ids.get(KEY)))
        if record is None:
            continue
        known = record.regional_dates.get(
            release.region, (record.release_date, record.release_precision)
        )
        if fix := _corrected((release.release_date, release.release_precision), known):
            found.append(Correction(release, *fix))
    return found


def find() -> list[Correction]:
    """Asks IGDB for the dates of every matched game; may raise ProviderError."""
    works: dict[str, list[Work]] = {}
    for work in (
        Work.objects.filter(external_ids__has_key=KEY)
        .prefetch_related("releases__platform")
        .order_by("title", "pk")
    ):
        works.setdefault(str(work.external_ids[KEY]), []).append(work)
    source = IGDBSource()
    ids = [external_id for external_id in works if external_id.isdigit()]
    records: dict[str, list[GameRecord]] = {}
    for start in range(0, len(ids), UPDATE_BATCH):
        records |= source.dates(ids[start : start + UPDATE_BATCH])
    return [
        correction
        for external_id in ids
        if records.get(external_id)
        for work in works[external_id]
        for correction in _of_game(work, records[external_id])
    ]


@transaction.atomic
def apply(corrections: list[Correction]) -> None:
    for correction in corrections:
        entry = correction.entry
        if isinstance(entry, Work):
            entry.first_release_date = correction.start
            entry.first_release_precision = correction.precision
            entry.save(
                update_fields=["first_release_date", "first_release_precision", "updated_at"]
            )
        else:
            entry.release_date = correction.start
            entry.release_precision = correction.precision
            entry.save(update_fields=["release_date", "release_precision", "updated_at"])
