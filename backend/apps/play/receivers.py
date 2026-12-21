"""Play states and ratings follow a game that is merged into another."""

from typing import Any

from django.dispatch import receiver

from apps.catalog.models import Work
from apps.catalog.signals import work_merged

from .services.ratings import move_ratings
from .services.states import move_states


@receiver(work_merged)
def follow_merged_work(sender: Any, source: Work, target: Work, **kwargs: Any) -> None:
    move_states(source, target)
    move_ratings(source, target)
