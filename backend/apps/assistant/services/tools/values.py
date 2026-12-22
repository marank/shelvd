"""What occurs in a library, and which libraries there are."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from apps.collection.selectors.grouping import FIELDS, NONE_KEY, GroupValue
from apps.collection.selectors.items import list_items
from apps.collection.services.access import role_in

from ...schemas import ListValuesInput, NoInput
from .base import Context, find_library

VALUE_FIELDS = {
    "genres": "game.genres",
    "platforms": "platform.name",
    "series": "game.series",
    "franchises": "game.franchises",
    "modes": "game.modes",
    "perspectives": "game.perspectives",
    "developers": "game.developers",
    "publishers": "publisher.name",
    "play_status": "play.anywhere",
}


def list_values(ctx: Context, q: ListValuesInput) -> dict[str, Any]:
    library = find_library(ctx, q.library)
    field = VALUE_FIELDS[q.field]
    values: dict[str, GroupValue] = {}
    games: dict[str, set[UUID]] = {}  # per value: a game owned twice counts once
    for item in list_items(library, user=ctx.user, reads=[field]):
        for value in FIELDS[field](item):
            if value.key != NONE_KEY:
                values[value.key] = value
                games.setdefault(value.key, set()).add(item.release.work_id)
    listed = sorted(values.values(), key=lambda value: value.sort)
    return {
        "library": library.name,
        "field": q.field,
        "values": [{"name": value.label, "count": len(games[value.key])} for value in listed],
    }


def list_libraries(ctx: Context, q: NoInput) -> dict[str, Any]:
    return {
        "libraries": [
            {
                "id": str(library.pk),
                "name": library.name,
                "your_role": role_in(library, ctx.user),
                "copies": library.items.count(),
            }
            for library in ctx.libraries
        ]
    }
