"""Proposing changes. The one tool that leaves something behind – a `ChangeSet` the person
sees with old and new values and applies in shelvd themselves; the collection stays as it
is until then. What is unclear comes back as a question for the person.

Like the other tools it gives nothing private away: for copies it only confirms what it was
told, never what is recorded there or whether anything differs."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any, cast
from uuid import UUID

from django.utils import timezone

from apps.accounts.models import User
from apps.catalog.models import Release, Work
from apps.catalog.selectors.review import can_edit
from apps.collection.models import Item, ItemStatus, Library, Role
from apps.collection.selectors.items import base_queryset
from apps.collection.services.access import role_in
from apps.core.services.language import reader_language
from apps.play.models import PlayStatus

from ...models import ChangeSet, ChangeStatus
from ...schemas import ChangeInput, ProposeChangesInput
from ..changes import views
from ..changes.entries import Entry, Own, Target, fields_of, load, result
from ..changes.fields import FIELDS, PUBLIC, SINGULAR, YES, Level, Values, same
from ..changes.names import Names, UnclearError, key
from .base import Context, ToolError, find_library
from .games import find_games

KEPT = timedelta(days=30)
MAX_ENTRIES = 500
MAX_TOLD = 20  # entries described to the model; the person sees all of them
MAX_PROBLEMS = 8

type Operations = dict[str, dict[str, Any]]  # set/add/remove → field → what was given


@dataclass
class Draft:
    user: User
    library: Library
    names: Names
    entries: dict[str, Entry] = field(default_factory=dict)
    problems: list[str] = field(default_factory=list)

    @property
    def edits_copies(self) -> bool:
        return role_in(self.library, self.user) in ("owner", Role.EDITOR.value)

    def ask(self, problem: object) -> None:
        text = str(problem)
        if text not in self.problems:
            self.problems.append(text)


def propose_changes(ctx: Context, q: ProposeChangesInput) -> dict[str, Any]:
    library = find_library(ctx, q.library)
    draft = Draft(ctx.user, library, Names(ctx.user, library, q.new_names or []))
    for change in q.changes:
        _take(draft, change)
    view = None
    if q.view is not None:
        try:
            view = views.draft(library, ctx.user, q.view)
        except views.UnclearError as unclear:
            draft.ask(unclear)
    elif not q.changes:
        raise ToolError("Nothing to propose: give changes, a view, or both.")
    if draft.problems:
        raise ToolError(
            "Nothing was proposed yet. Settle this first – ask the person where only they "
            "can know –, then send all the changes again:\n- "
            + "\n- ".join(draft.problems[:MAX_PROBLEMS])
        )
    entries = list(draft.entries.values())
    if len(entries) > MAX_ENTRIES:
        raise ToolError(f"Too much at once: at most {MAX_ENTRIES} games, releases and copies.")
    told = _told(entries, ctx.user)
    if not told and view is None:
        raise ToolError("Nothing to change: it is recorded like that already.")
    own = ChangeSet.objects.filter(user=ctx.user)
    own.filter(created_at__lt=timezone.now() - KEPT).delete()
    if q.replaces:
        own.filter(pk=q.replaces, status=ChangeStatus.OPEN).update(
            status=ChangeStatus.DISCARDED, entries=[]
        )
    made = ChangeSet.objects.create(user=ctx.user, library=library, entries=entries, view=view)
    answer = {
        "proposal_id": str(made.pk),
        "library": library.name,
        "status": (
            "Proposed, not changed yet: the person has to check the changes in shelvd and "
            "press Apply there. Say so; don't claim it is done."
        ),
        "total": len(told),
        "changes": told[:MAX_TOLD],
    }
    if view is not None:
        # Not what it finds: that is for the person to see.
        answer["view"] = {"name": view["name"], "filters": len(view["filters"])}
    if ctx.base_url:
        answer["review_at"] = f"{ctx.base_url}/assistant/changes/{made.pk}"
    return answer


def _operations(change: ChangeInput) -> Operations:
    given: Operations = {
        name: part.model_dump(exclude_none=True, mode="json")
        for name, part in (("set", change.set), ("add", change.add), ("remove", change.remove))
        if part is not None
    }
    given.setdefault("set", {}).update({name: [] for name in change.clear or []})
    # Kept per language; without one said, it is the person's.
    if "summary" in given["set"]:
        text = given["set"].pop("summary")
        given["set"].setdefault(f"summary_{reader_language().split('-')[0]}", text)
    # A tick: there or not.
    done = given["set"].get("completed_100_percent")
    if done is not None:
        given["set"]["completed_100_percent"] = YES if done else []
    return {name: fields for name, fields in given.items() if fields}


def _take(draft: Draft, change: ChangeInput) -> None:
    given = _operations(change)
    touched = {name for fields in given.values() for name in fields}
    if not touched:
        draft.ask('A change says nothing to change: give "set", "add", "remove" or "clear".')
        return
    copies = _copies(draft, change)
    if not copies or not _may(draft, touched, copies):
        return
    if touched & FINISHED_ONLY and given.get("set", {}).get("play_status") != PlayStatus.FINISHED:
        draft.ask(
            f"{_list(touched & FINISHED_ONLY)}: only said of a finished game – set play_status "
            "to finished along with it."
        )
    resolved = _resolve(draft, given)
    levels: tuple[Level, ...] = ("work", "release", "item", "play", "rating")
    for level in levels:
        names = {name for name in touched if FIELDS[name].level == level}
        if names:
            targets = _targets(draft, change, level, copies)
            if len(targets) > 1 and names & SINGULAR:
                draft.ask(f"{_list(names & SINGULAR)} can only be set for one entry at a time.")
            for target in targets:
                _add(draft, level, target, names, resolved)


def _resolve(draft: Draft, given: Operations) -> dict[str, dict[str, Values]]:
    resolved: dict[str, dict[str, Values]] = {}
    for operation, fields in given.items():
        for name, value in fields.items():
            try:
                values = [] if value == [] else draft.names.values(name, value)
            except UnclearError as question:
                draft.ask(question)
            else:
                resolved.setdefault(operation, {})[name] = values
    return resolved


def _may(draft: Draft, touched: set[str], copies: list[Item]) -> bool:
    """Whether the person may change all this themselves – before any name is looked up."""
    allowed = True
    own = {name for name in touched if FIELDS[name].level == "item"}
    if own and not draft.edits_copies:
        draft.ask(f'The person may only look at "{draft.library.name}", not change its copies.')
        allowed = False
    entries: list[tuple[set[str], Iterable[Work | Release]]] = [
        (
            {n for n in touched if FIELDS[n].level == "work"},
            {i.release.work_id: i.release.work for i in copies}.values(),
        ),
        (
            {n for n in touched if FIELDS[n].level == "release"},
            {i.release_id: i.release for i in copies}.values(),
        ),
    ]
    for names, found in entries:
        if names and not all(can_edit(draft.user, entry) for entry in found):
            draft.ask(
                f"{_list(names)}: only admins may change this, because it applies to everyone "
                "using shelvd. The person can change what belongs to their own copy (owner, "
                "location, condition, copy_title, tags, notes …). Tell them."
            )
            allowed = False
    return allowed


def _games(draft: Draft, change: ChangeInput) -> list[UUID]:
    if change.matching is None:
        return list(change.game_ids or [])
    hits = find_games(draft.library, draft.user, change.matching)
    return [game.item.release.work_id for game in hits]


def _copies(draft: Draft, change: ChangeInput) -> list[Item]:
    """The copies the change is about, and through them its games and releases."""
    games = _games(draft, change)
    if not games and not change.copy_ids:
        draft.ask(
            "No game matches these filters."
            if change.matching
            else 'Say which games: "game_ids" from search_games, or "matching".'
        )
        return []
    items = base_queryset(draft.library)
    if games:
        items = items.filter(release__work_id__in=games)
    if change.copy_ids:
        items = items.filter(pk__in=change.copy_ids)
    found = list(items.order_by("release__work__title", "pk"))
    missing = {
        *(set(games) - {item.release.work_id for item in found}),
        *(set(change.copy_ids or []) - {item.pk for item in found}),
    }
    if missing:
        draft.ask(f'Not in "{draft.library.name}": {_list(map(str, missing))}.')
        return []
    platforms = change.platforms or (change.matching.platforms if change.matching else None)
    if platforms:
        # The filters find "Switch 2" for "Switch" too: such games just aren't meant.
        found = _on(draft, found, platforms, named=change.matching is None)
    return found if change.copy_ids else _present(found)


def _present(items: list[Item]) -> list[Item]:
    """Without the copies that were sold – unless a game has no other."""
    owned = {item.release.work_id for item in items if item.status == ItemStatus.OWNED}
    return [i for i in items if i.status == ItemStatus.OWNED or i.release.work_id not in owned]


def _on(draft: Draft, items: list[Item], platforms: list[str], *, named: bool) -> list[Item]:
    """The copies on these platforms. A game the person `named` must have one there."""
    wanted: set[str | None] = set()
    for name in platforms:
        try:
            wanted.update(value["id"] for value in draft.names.values("platform", name))
        except UnclearError as question:
            draft.ask(question)
            return []
    found = [item for item in items if str(item.release.platform_id) in wanted]
    if not found and not named:
        draft.ask(f"No game matches these filters on {_list(platforms)}.")
    there = {item.release.work_id for item in found}
    for item in items if named else ():
        if item.release.work_id not in there:
            draft.ask(f'"{item.release.work.title}" is not there on {_list(platforms)}.')
    return found


def _targets(draft: Draft, change: ChangeInput, level: Level, copies: list[Item]) -> list[Target]:
    """The entries of a level; a game with several is asked about unless all are meant."""
    works = {item.release.work_id: item.release.work for item in copies}
    if level == "work":
        return list(works.values())
    if level == "rating":
        return [Own(work) for work in works.values()]
    # game → its entries on this level → a copy that stands for each
    found: dict[UUID, dict[UUID, Item]] = {}
    for item in copies:
        pk = {"item": item.pk, "play": item.release.platform_id}.get(level, item.release_id)
        found.setdefault(item.release.work_id, {}).setdefault(pk, item)
    if not (change.all_copies or change.matching or change.copy_ids):
        for entries in found.values():
            if len(entries) > 1:
                draft.ask(_which(level, list(entries.values())))
    chosen = [item for entries in found.values() for item in entries.values()]
    if level == "play":
        return [Own(item.release.work, item.release.platform) for item in chosen]
    return list(chosen) if level == "item" else [item.release for item in chosen]


def _which(level: Level, copies: list[Item]) -> str:
    title = copies[0].release.work.title
    if level == "play":
        those = ", ".join(item.release.platform.name for item in copies[:12])
        return (
            f'The person has "{title}" on several platforms: {those}. Unless they said on '
            "which they played it, ask; then name it in platforms, or set all_copies if "
            "all are meant."
        )
    kind = "copies" if level == "item" else "releases"
    those = "; ".join(f"{_box(item.release)} (copy_id {item.pk})" for item in copies[:12])
    return (
        f'There are several {kind} of "{copies[0].release.work.title}" here: {those}. Unless '
        "the person said which, ask; then name them in platforms or copy_ids, or set "
        "all_copies if all are meant."
    )


def _box(release: Release) -> str:
    parts = (release.platform.name, release.region, release.edition)
    return ", ".join(part for part in parts if part)


def _add(
    draft: Draft,
    level: Level,
    target: Target,
    names: set[str],
    resolved: dict[str, dict[str, Values]],
) -> None:
    pk = str(target.pk)
    new: Entry = {"level": level, "id": pk, "work_id": str(_work(target).pk)}
    if isinstance(target, Own) and target.platform:
        new["platform_id"] = str(target.platform.pk)
    entry = draft.entries.setdefault(pk, new)
    twice = names & set(fields_of(entry))
    if twice:
        draft.ask(f"{_list(twice)}: given more than once for the same entry.")
    fields: dict[str, Any] = dict(entry)
    for operation in ("set", "add", "remove"):
        values = {n: v for n, v in resolved.get(operation, {}).items() if n in names}
        if values:
            fields[operation] = {**fields.get(operation, {}), **values}
    draft.entries[pk] = cast(Entry, fields)


def _release(target: Any) -> Release:
    release: Release = target.release if isinstance(target, Item) else target
    return release


def _work(target: Target) -> Work:
    if isinstance(target, Work):
        return target
    return target.work if isinstance(target, Own) else _release(target).work


def _where(target: Target) -> str:
    """Which of a game's entries: the box, or the platform played on."""
    if isinstance(target, Own):
        return target.platform.name if target.platform else ""
    return "" if isinstance(target, Work) else _box(_release(target))


def _told(entries: list[Entry], user: User) -> list[dict[str, Any]]:
    """The proposal in the model's words. Catalog fields come with their present value and
    are left out where nothing would change; of copies only what was asked for is named."""
    targets = load(entries, user)
    told = []
    for entry in entries:
        target = targets[entry["id"]]
        fields = {name: said for name in fields_of(entry) if (said := _said(entry, name, target))}
        if fields:
            line: dict[str, Any] = {"title": _work(target).title, "level": LEVELS[entry["level"]]}
            if where := _where(target):
                line["which"] = where
            told.append({**line, "fields": fields})
    return told


def _said(entry: Entry, name: str, target: Target) -> object:
    """What the model is told of one field; None where nothing would change."""
    if name not in PUBLIC:
        return "as asked"
    old = FIELDS[name].read(target)
    new = result(entry, name, old)
    return None if same(old, new) else {"from": _names(old), "to": _names(new)}


LEVELS: dict[Level, str] = {
    "work": "game, for everyone",
    "release": "release, for everyone",
    "item": "copy, this library only",
    "play": "the person's own play status",
    "rating": "the person's own rating",
}
FINISHED_ONLY = {"finished_on", "completed_100_percent"}


def _names(values: Values) -> list[str]:
    return [value["name"] for value in values]


def _list(names: Iterable[str]) -> str:
    return ", ".join(sorted(names, key=key))
