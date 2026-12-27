"""A game's videos in the order they are shown."""

from __future__ import annotations

from collections.abc import Iterable

from ..models import WorkVideo
from ..models.work_video import MANUAL


def _rank(video: WorkVideo) -> int:
    name = video.name.casefold()
    if video.source == MANUAL:
        return 0
    if "trailer" in name:
        return 1
    return 2 if "gameplay" in name else 3


def in_order(videos: Iterable[WorkVideo]) -> list[WorkVideo]:
    """What an admin added, then trailers, gameplay and the rest."""
    return sorted(videos, key=lambda video: (_rank(video), video.position, video.created_at))
