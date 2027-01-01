"""Reading a person's play states."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from uuid import UUID

from django.db.models import QuerySet

from apps.accounts.models import User

from ..models import PlayState, PlayStatus
from .ratings import ratings_of

# How far a status is, to say how far a game is on any platform: finished on one counts
# before started on another, a paused game before a dropped one.
RANK = {
    PlayStatus.UNPLAYED: 0,
    PlayStatus.DROPPED: 1,
    PlayStatus.PAUSED: 2,
    PlayStatus.STARTED: 3,
    PlayStatus.FINISHED: 4,
}
# The order statuses are listed in (groups, sorting).
ORDER = {status: index for index, status in enumerate(PlayStatus.values)}


def states_of(user: User, work_ids: Iterable[UUID] | None = None) -> QuerySet[PlayState]:
    """The person's entries, of these games or of all."""
    states = PlayState.objects.filter(user=user).select_related("platform__manufacturer")
    if work_ids is not None:
        states = states.filter(work_id__in=set(work_ids))
    return states.order_by("platform__name", "created_at")


def furthest(statuses: Iterable[str]) -> str:
    """The status that is furthest along; unplayed for none."""
    return max(statuses, key=lambda status: RANK[PlayStatus(status)], default=PlayStatus.UNPLAYED)


@dataclass(frozen=True)
class Played:
    """A person's status with a game on one platform, and how far they are with it on any."""

    status: str = PlayStatus.UNPLAYED
    completed: bool = False
    finished_on: date | None = None
    anywhere: str = PlayStatus.UNPLAYED
    # How much they liked the game (1–10): the game's, the same on every platform.
    rating: int | None = None


def played(user: User, pairs: Iterable[tuple[UUID, UUID]]) -> dict[tuple[UUID, UUID], Played]:
    """Per (game, platform) asked for: the person's status there and their rating of the
    game. Two queries for all."""
    wanted = set(pairs)
    ratings = ratings_of(user, {work for work, _p in wanted})
    by_work: dict[UUID, list[PlayState]] = {}
    for state in PlayState.objects.filter(user=user, work_id__in={work for work, _p in wanted}):
        by_work.setdefault(state.work_id, []).append(state)
    result: dict[tuple[UUID, UUID], Played] = {}
    for work_id, platform_id in wanted:
        states = by_work.get(work_id, [])
        anywhere = furthest(state.status for state in states)
        here = next((state for state in states if state.platform_id == platform_id), None)
        rating = ratings.get(work_id)
        result[work_id, platform_id] = (
            Played(here.status, here.completed, here.finished_on, anywhere, rating)
            if here
            else Played(anywhere=anywhere, rating=rating)
        )
    return result
