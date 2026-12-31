"""The collection as a whole: a series with its gaps, and the figures of a library."""

from __future__ import annotations

from collections import Counter
from typing import Any

from django.db.models import Q

from apps.catalog.models import Franchise, MediaType, Series, Work
from apps.collection.models import Item, ItemStatus
from apps.collection.selectors.grouping import played
from apps.play.models import PlayStatus
from apps.play.selectors.ratings import ratings_of
from apps.play.selectors.states import furthest, states_of

from ...schemas import CollectionStatsInput, SeriesOverviewInput
from .base import Context, ToolError, find_library, labels
from .games import games_of

MAX_SERIES_GAMES = 100
MAX_NAMES = 20
TOP = 15


def _lines(name: str) -> tuple[list[Series], list[Franchise]]:
    """The series and franchise of that name; else the only ones containing it."""
    wanted = name.strip()
    series = list(Series.objects.filter(name__iexact=wanted))
    franchises = list(Franchise.objects.filter(name__iexact=wanted))
    if series or franchises:
        return series, franchises
    series = list(Series.objects.filter(name__icontains=wanted).order_by("name"))
    franchises = list(Franchise.objects.filter(name__icontains=wanted).order_by("name"))
    names = sorted({s.name for s in series} | {f.name for f in franchises})
    if not names:
        raise ToolError(f'No series or franchise "{wanted}". list_values gives their names.')
    if len(names) > 1:
        listed = ", ".join(f'"{found}"' for found in names[:MAX_NAMES])
        raise ToolError(f'Several match "{wanted}", name one: {listed}.')
    return series, franchises


def series_overview(ctx: Context, q: SeriesOverviewInput) -> dict[str, Any]:
    library = find_library(ctx, q.library)
    series, franchises = _lines(q.name)
    works = sorted(
        Work.objects.filter(Q(series__in=series) | Q(franchises__in=franchises))
        .exclude(media_type=MediaType.TOY)  # figures of the series are no games of it
        .distinct()
        .order_by("title", "pk")
        .prefetch_related("releases__platform"),
        key=lambda work: work.first_sort_date,
    )
    ids = [work.pk for work in works]
    owned: dict[Any, set[str]] = {}
    for item in Item.objects.filter(
        library=library, status=ItemStatus.OWNED, release__work_id__in=ids
    ).select_related("release__platform"):
        owned.setdefault(item.release.work_id, set()).add(item.release.platform.name)
    statuses: dict[Any, list[str]] = {}
    for state in states_of(ctx.user, ids):
        statuses.setdefault(state.work_id, []).append(state.status)
    ratings = ratings_of(ctx.user, ids)
    return {
        "library": library.name,
        "series": [line.name for line in series],
        "franchises": [line.name for line in franchises],
        "total": len(works),
        "owned": len(owned),
        "note": "Knows what is in shelvd's catalog; the series may have more.",
        "entries": [
            {
                "id": str(work.pk),
                "title": work.title,
                "first_released": work.first_release_date.isoformat()
                if work.first_release_date
                else None,
                # The date is the first day of the period; this says how long that is.
                "first_released_precision": work.first_release_precision,
                "in_collection": work.pk in owned,
                "owned_on": sorted(owned.get(work.pk, ())),
                "known_platforms": sorted({r.platform.name for r in work.releases.all()}),
                "play_status": furthest(statuses.get(work.pk, [])),
                "my_rating": ratings.get(work.pk),
            }
            for work in works[:MAX_SERIES_GAMES]
        ],
    }


def _top(counted: Counter[str]) -> list[dict[str, Any]]:
    ranked = sorted(counted.items(), key=lambda entry: (-entry[1], entry[0].lower()))
    return [{"name": name, "count": count} for name, count in ranked[:TOP]]


def collection_stats(ctx: Context, q: CollectionStatsInput) -> dict[str, Any]:
    library = find_library(ctx, q.library)
    games = [game for game in games_of(library, ctx.user) if game.owned]
    statuses = Counter(str(played(game.item).anywhere) for game in games)
    ratings = [rating for game in games if (rating := played(game.item).rating) is not None]
    unplayed = [game for game in games if played(game.item).anywhere == PlayStatus.UNPLAYED]
    lengths = [float(game.hours) for game in unplayed if game.hours is not None]
    return {
        "library": library.name,
        "titles": len(games),
        "copies": Item.objects.filter(library=library, status=ItemStatus.OWNED).count(),
        "by_play_status": {status: statuses[status] for status in PlayStatus.values},
        "by_platform": _top(Counter(name for game in games for name in game.owned_on)),
        "by_genre": _top(Counter(n for game in games for n in labels(game.item, "game.genres"))),
        "by_series": _top(Counter(n for game in games for n in labels(game.item, "game.series"))),
        "by_decade": _top(Counter(f"{g.year // 10 * 10}s" for g in games if g.year)),
        "my_ratings": {
            "rated": len(ratings),
            "average": round(sum(ratings) / len(ratings), 1) if ratings else None,
        },
        "unplayed_hours_main_story": {
            "hours": round(sum(lengths), 1),
            "with_known_length": len(lengths),
            "without": len(unplayed) - len(lengths),
        },
    }
