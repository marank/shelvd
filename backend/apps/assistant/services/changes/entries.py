"""One game, release or copy of a proposal: what is to happen to its fields."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any, NotRequired, TypedDict
from uuid import UUID

from apps.catalog.models import Release, Work
from apps.collection.models import Item

from .fields import FIELDS, Level, Values


class Entry(TypedDict):
    level: Level
    id: str
    work_id: str
    set: NotRequired[dict[str, Values]]  # an empty list clears the field
    add: NotRequired[dict[str, Values]]
    remove: NotRequired[dict[str, Values]]


def _token(value: Any) -> str:
    return str(value["id"] or value["name"].casefold())


def result(entry: Entry, field: str, now: Values) -> Values:
    """What the field holds once the entry is applied to what it holds now."""
    values = entry.get("set", {}).get(field, now)
    gone = {_token(value) for value in entry.get("remove", {}).get(field, [])}
    kept = [value for value in values if _token(value) not in gone]
    there = {_token(value) for value in kept}
    more = [v for v in entry.get("add", {}).get(field, []) if _token(v) not in there]
    return kept + more


def fields_of(entry: Entry) -> list[str]:
    """The fields it touches, in the order they are defined."""
    touched = {*entry.get("set", {}), *entry.get("add", {}), *entry.get("remove", {})}
    return [name for name in FIELDS if name in touched]


def load(entries: Iterable[Entry]) -> dict[str, Work | Release | Item]:
    """The games, releases and copies themselves, by id; those deleted meanwhile are missing."""
    ids: dict[Level, list[UUID]] = {"work": [], "release": [], "item": []}
    for entry in entries:
        ids[entry["level"]].append(UUID(entry["id"]))
    works = Work.objects.filter(pk__in=ids["work"]).prefetch_related(
        "genres", "developers", "series", "franchises", "releases"
    )
    releases = (
        Release.objects.filter(pk__in=ids["release"])
        .select_related("work", "platform", "publisher")
        .prefetch_related("developers")
    )
    items = (
        Item.objects.filter(pk__in=ids["item"])
        .select_related("release__work", "release__platform", "location", "owner")
        .prefetch_related("tags")
    )
    return {str(found.pk): found for group in (works, releases, items) for found in group}
