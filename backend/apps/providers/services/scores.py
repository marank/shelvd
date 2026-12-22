"""Critics' and players' scores and the times to beat from the metadata source a game is
matched with (IGDB): asked for many games at once by their ids, so no search, no wrong
match and no quota to speak of. They are kept in the source's fact of the game and renewed
once a week by the scheduler (`refresh_due`) or by `manage.py refresh_scores`."""

from __future__ import annotations

import logging
from datetime import timedelta

from django.utils import timezone

from apps.catalog.models import Work, WorkFact
from apps.catalog.selectors.play_times import NAMES

from ..models import Integration
from ..sources.base import ProviderError
from ..sources.igdb import SCORE_BATCH, IGDBSource
from .integrations import config, record_error, record_ok

logger = logging.getLogger(__name__)

KEY = "igdb"
SCORES = ("score", "critics", "user_score")
EVERY = timedelta(days=7)


def refresh_scores() -> int:
    """Every matched game's scores as the source has them now; the number of games asked."""
    source = IGDBSource()
    if not source.enabled():
        return 0
    works = {
        str(work.external_ids[KEY]): work
        for work in Work.objects.filter(external_ids__has_key=KEY).order_by("pk")
        if str(work.external_ids[KEY]).isdigit()
    }
    facts = {fact.work_id: fact for fact in WorkFact.objects.filter(source=KEY)}
    ids = list(works)
    now = timezone.now()
    for start in range(0, len(ids), SCORE_BATCH):
        try:
            batch = ids[start : start + SCORE_BATCH]
            found = source.scores(batch)
            times = source.play_times(batch)
            record_ok(KEY)
        except ProviderError as exc:
            record_error(KEY, str(exc))
            return start
        for external_id, (title, url, scores) in found.items():
            work = works[external_id]
            fact = facts.get(work.pk) or WorkFact(work=work, source=KEY, external_id=external_id)
            # Scores and times are what the source says now: one it no longer gives goes.
            kept = {
                name: value
                for name, value in fact.values.items()
                if name not in SCORES and name not in NAMES
            }
            fact.values = {**kept, **scores, **times.get(external_id, {})}
            fact.title = fact.title or title
            fact.url = fact.url or url
            fact.status = WorkFact.Status.OK
            fact.fetched_at = now
            fact.save()
    return len(ids)


def refresh_due() -> dict[str, int]:
    """The scheduler's job: once a week, while the source is switched on."""
    cfg = config(KEY)
    last = cfg.row.last_run_at if cfg.row else None
    now = timezone.now()
    if not cfg.active or (last is not None and now - last < EVERY):
        return {}
    done = refresh_scores()
    Integration.objects.filter(key=KEY).update(last_run_at=now)
    logger.info("scheduler: %s refreshed the scores of %d games", KEY, done)
    return {KEY: done}
