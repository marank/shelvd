"""One game, release or copy of a proposal: what is to happen to its fields."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any, NotRequired, TypedDict
from uuid import UUID, uuid5

from apps.accounts.models import User
from apps.catalog.models import Platform, Release, Work
from apps.collection.models import Item
from apps.play.models import PlayState, WorkRating

from .fields import FIELDS, Level, Values

OWN = UUID("5f3c1a0e-7d2b-4c58-9a41-0b6e2d9f8c13")  # namespace of the ids below


@dataclass(frozen=True)
class Own:
    """What a person says of a game themselves: how far they are with it on a platform
    or – without one – their rating. It has no row of its own while nothing is said, so
    its id is made from what it is about."""

    work: Work
    platform: Platform | None = None
    state: PlayState | None = None
    rating: int | None = None

    @property
    def pk(self) -> UUID:
        return own_id(self.work.pk, self.platform.pk if self.platform else None)


def own_id(work_id: UUID | str, platform_id: UUID | str | None) -> UUID:
    return uuid5(OWN, f"{work_id}:{platform_id or ''}")


type Target = Work | Release | Item | Own


class Entry(TypedDict):
    level: Level
    id: str
    work_id: str
    platform_id: NotRequired[str]  # of a play status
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


def load(entries: Iterable[Entry], user: User | None = None) -> dict[str, Target]:
    """The games, releases and copies themselves, by id; those deleted meanwhile are missing.
    `user`: whose play status and rating to read – without, only what they are about."""
    entries = list(entries)
    ids: dict[str, list[UUID]] = {"work": [], "release": [], "item": []}
    for entry in entries:
        if entry["level"] in ids:
            ids[entry["level"]].append(UUID(entry["id"]))
    works = Work.objects.filter(pk__in=ids["work"]).prefetch_related(
        "genres", "developers", "series", "franchises", "releases"
    )
    releases = (
        Release.objects.filter(pk__in=ids["release"])
        .select_related("work", "platform__manufacturer", "publisher")
        .prefetch_related("developers")
    )
    items = (
        Item.objects.filter(pk__in=ids["item"])
        .select_related("release__work", "release__platform__manufacturer", "location", "owner")
        .prefetch_related("tags")
    )
    found: dict[str, Target] = {
        str(one.pk): one for group in (works, releases, items) for one in group
    }
    return found | _own(entries, user)


def _own(entries: list[Entry], user: User | None) -> dict[str, Target]:
    own = [entry for entry in entries if entry["level"] in ("play", "rating")]
    if not own:
        return {}
    works = Work.objects.prefetch_related("releases").in_bulk(
        [UUID(entry["work_id"]) for entry in own]
    )
    platforms = Platform.objects.in_bulk(
        [UUID(entry["platform_id"]) for entry in own if "platform_id" in entry]
    )
    states: dict[tuple[UUID, UUID], PlayState] = {}
    ratings: dict[UUID, int] = {}
    if user is not None:
        for state in PlayState.objects.filter(user=user, work_id__in=works):
            states[state.work_id, state.platform_id] = state
        ratings = dict(
            WorkRating.objects.filter(user=user, work_id__in=works).values_list("work_id", "rating")
        )
    found: dict[str, Target] = {}
    for entry in own:
        work = works.get(UUID(entry["work_id"]))
        if work is None:
            continue
        if entry["level"] == "rating":
            found[entry["id"]] = Own(work, rating=ratings.get(work.pk))
        elif platform := platforms.get(UUID(entry["platform_id"])):
            found[entry["id"]] = Own(work, platform, states.get((work.pk, platform.pk)))
    return found
