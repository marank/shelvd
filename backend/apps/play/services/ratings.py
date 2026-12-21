"""Writing a person's ratings of games."""

from __future__ import annotations

from uuid import UUID

from django.utils.translation import gettext as _
from ninja.errors import HttpError

from apps.accounts.models import User
from apps.catalog.models import Work

from ..models import PlayRating


def set_rating(user: User, work_id: UUID, rating: int) -> PlayRating:
    work = Work.objects.filter(pk=work_id).first()
    if work is None:
        raise HttpError(404, _("Not found."))
    entry, _created = PlayRating.objects.update_or_create(
        user=user, work=work, defaults={"rating": rating}
    )
    return entry


def clear_rating(user: User, work_id: UUID) -> None:
    PlayRating.objects.filter(user=user, work_id=work_id).delete()


def move_ratings(source: Work, target: Work) -> None:
    """A game goes into another: its ratings follow. Who rated both keeps what they said
    of the game that stays."""
    rated = set(PlayRating.objects.filter(work=target).values_list("user_id", flat=True))
    PlayRating.objects.filter(work=source, user_id__in=rated).delete()
    PlayRating.objects.filter(work=source).update(work=target)
