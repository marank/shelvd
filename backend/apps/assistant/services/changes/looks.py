"""How a changed game, release or copy looks: its cover and platform badge. Added when a
proposal is shown – never stored, and no part of what counts as changed in between."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import replace
from typing import Any

from apps.catalog.models import Work
from apps.collection.models import Item

from .entries import Own, Target, load
from .preview import Preview

UNKNOWN = {"cover_url": None, "cover_aspect": None, "badge": None}  # deleted meanwhile


def _look(target: Target) -> dict[str, Any]:
    if isinstance(target, Own):
        url, aspect = target.work.shown_cover()
        return {"cover_url": url, "cover_aspect": aspect, "badge": target.platform}
    if isinstance(target, Work):
        url, aspect = target.shown_cover()
        return {"cover_url": url, "cover_aspect": aspect, "badge": None}
    release = target.release if isinstance(target, Item) else target
    return {
        "cover_url": target.cover_url,
        "cover_aspect": target.cover_aspect,
        "badge": release.platform,
    }


def with_looks(entries: Iterable[Any]) -> list[dict[str, Any]]:
    entries = list(entries)
    targets = load(entries)
    return [
        {**entry, **(_look(targets[entry["id"]]) if entry["id"] in targets else UNKNOWN)}
        for entry in entries
    ]


def dressed(seen: Preview) -> Preview:
    return replace(seen, entries=with_looks(seen.entries))
