"""What changes about games at the metadata source they are matched with (IGDB): critics'
and players' scores, the times to beat, the videos (trailers) and what a game is to others
(a remake of …, in the collection …). Asked for many games at once by their ids, so no
search, no wrong match and no quota to speak of. Scores and times are kept in the source's
fact of the game, videos as its `WorkVideo`s, and renewed once a week by the scheduler
(`refresh_due`) or by `manage.py refresh_games`."""

from __future__ import annotations

import logging
from datetime import timedelta

from django.utils import timezone

from apps.catalog.models import Work, WorkFact
from apps.catalog.selectors.play_times import NAMES
from apps.catalog.services import relations, videos

from ..models import Integration
from ..sources.base import ProviderError
from ..sources.igdb import UPDATE_BATCH, IGDBSource
from .integrations import config, record_error, record_ok

logger = logging.getLogger(__name__)

KEY = "igdb"
SCORES = ("score", "critics", "user_score")
EVERY = timedelta(days=7)


def refresh_games() -> int:
    """Asks the source again for every matched game; the number of games asked."""
    source = IGDBSource()
    if not source.enabled():
        return 0
    works = {
        str(work.external_ids[KEY]): work
        for work in Work.objects.filter(external_ids__has_key=KEY)
        .prefetch_related("videos")
        .order_by("pk")
        if str(work.external_ids[KEY]).isdigit()
    }
    facts = {fact.work_id: fact for fact in WorkFact.objects.filter(source=KEY)}
    ids = list(works)
    now = timezone.now()
    for start in range(0, len(ids), UPDATE_BATCH):
        try:
            batch = ids[start : start + UPDATE_BATCH]
            found = source.updates(batch)
            times = source.play_times(batch)
            record_ok(KEY)
        except ProviderError as exc:
            record_error(KEY, str(exc))
            return start
        for external_id, update in found.items():
            work = works[external_id]
            fact = facts.get(work.pk) or WorkFact(work=work, source=KEY, external_id=external_id)
            # Scores and times are what the source says now: one it no longer gives goes.
            kept = {
                name: value
                for name, value in fact.values.items()
                if name not in SCORES and name not in NAMES
            }
            fact.values = {**kept, **update.scores, **times.get(external_id, {})}
            fact.title = fact.title or update.title
            fact.url = fact.url or update.url
            fact.status = WorkFact.Status.OK
            fact.fetched_at = now
            fact.save()
            videos.sync(work, KEY, update.videos)
            relations.from_source(
                work,
                update.variant,
                works.get(update.based_on),
                [works[bundle] for bundle in update.collections if bundle in works],
            )
    return len(ids)


def refresh_due() -> dict[str, int]:
    """The scheduler's job: once a week, while the source is switched on."""
    cfg = config(KEY)
    last = cfg.row.last_run_at if cfg.row else None
    now = timezone.now()
    if not cfg.active or (last is not None and now - last < EVERY):
        return {}
    done = refresh_games()
    Integration.objects.filter(key=KEY).update(last_run_at=now)
    logger.info("scheduler: %s refreshed %d games", KEY, done)
    return {KEY: done}
