"""Reading a person's ratings of games."""

from __future__ import annotations

from collections.abc import Iterable
from uuid import UUID

from apps.accounts.models import User

from ..models import PlayRating


def ratings_of(user: User, work_ids: Iterable[UUID]) -> dict[UUID, int]:
    """Game → the person's rating, for those of the games they rated. One query."""
    return dict(
        PlayRating.objects.filter(user=user, work_id__in=set(work_ids)).values_list(
            "work_id", "rating"
        )
    )
