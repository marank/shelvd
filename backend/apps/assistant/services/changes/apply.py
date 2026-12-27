"""Carrying out a proposal: all that is still ticked, or nothing."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any
from uuid import UUID

from django.db import transaction
from django.db.models import Model
from django.utils import timezone
from django.utils.translation import gettext as _
from ninja.errors import HttpError
from pydantic import ValidationError

from apps.accounts.models import User
from apps.catalog.models import Work
from apps.collection.models import Library, Location, Person
from apps.collection.schemas import EditorIn
from apps.collection.services import editor
from apps.play.schemas import PlayStateIn
from apps.play.services import ratings, states

from ...models import ChangeSet, ChangeStatus
from . import views
from .entries import Entry, Target, fields_of, load, result
from .fields import FIELDS, UNPLAYED, Values, merged
from .preview import Preview, find, preview

OWN_LEVELS = ("play", "rating")


def _stale() -> HttpError:
    return HttpError(409, _("Something has changed in the meantime. Check the changes again."))


def _open(user: User, change_set_id: UUID) -> ChangeSet:
    # Locked, so a second click waits and then finds it done.
    ChangeSet.objects.select_for_update().filter(pk=change_set_id, user=user).first()
    change_set = find(user, change_set_id)
    if change_set.status != ChangeStatus.OPEN:
        raise HttpError(409, _("These changes were already applied or discarded."))
    return change_set


@transaction.atomic
def discard(user: User, change_set_id: UUID) -> None:
    change_set = _open(user, change_set_id)
    change_set.status = ChangeStatus.DISCARDED
    change_set.entries = []
    change_set.view = None
    change_set.save(update_fields=["status", "entries", "view", "updated_at"])


@transaction.atomic
def apply(
    user: User,
    change_set_id: UUID,
    version: str,
    skip: Iterable[UUID] = (),
    skip_view: bool = False,
) -> Preview:
    """`version`: what the person was looking at. If anything of it has changed since, it is
    shown again rather than overwritten unseen (409). `skip`, `skip_view`: what they
    unticked."""
    change_set = _open(user, change_set_id)
    seen = preview(change_set)
    if seen.version != version:
        raise _stale()
    skipped = {str(pk) for pk in skip}
    lines = [line for line in seen.entries if line["id"] not in skipped]
    takes_view = change_set.view is not None and not skip_view
    if not lines and not takes_view:
        raise HttpError(400, _("There is nothing to apply."))
    wanted = {line["id"] for line in lines}
    entries: list[Entry] = [entry for entry in change_set.entries if entry["id"] in wanted]
    _save(entries, change_set.library, user)
    change_set.view = views.add(change_set, user) if takes_view else None
    change_set.status = ChangeStatus.APPLIED
    change_set.applied = lines
    change_set.applied_at = timezone.now()
    change_set.save(update_fields=["status", "applied", "applied_at", "view", "updated_at"])
    return preview(change_set)


def _save(entries: list[Entry], library: Library, user: User) -> None:
    """Game by game through the editor's service: it checks the rights on every level."""
    targets = load(entries, user)
    made: dict[tuple[type[Model], str], str] = {}
    requests: dict[str, dict[str, Any]] = {}
    # People and places are only added for copies, whose library the editor's rights cover.
    for entry in (entry for entry in entries if entry["level"] in OWN_LEVELS):
        _save_own(entry, targets.get(entry["id"]), user)
    for entry in (entry for entry in entries if entry["level"] not in OWN_LEVELS):
        patch: dict[str, Any] = {}
        for name in fields_of(entry):
            field = FIELDS[name]
            values = result(entry, name, field.read(targets[entry["id"]]))
            if field.refers_to in (Person, Location):
                values = _existing(field.refers_to, values, library, made)
            patch = merged(patch, field.patch(values))
        request = requests.setdefault(entry["work_id"], {"releases": [], "items": []})
        if entry["level"] == "work":
            request["work"] = patch
        else:
            request[f"{entry['level']}s"].append({"id": entry["id"], **patch})
    works = Work.objects.in_bulk([UUID(pk) for pk in requests])
    for work_id, request in requests.items():
        work = works.get(UUID(work_id))
        if work is None:
            raise _stale()
        try:
            data = EditorIn(**request)
        except ValidationError as exc:
            raise HttpError(400, _("These changes can't be saved.")) from exc
        editor.save(work, data, user)


def _save_own(entry: Entry, target: Target | None, user: User) -> None:
    """The person's own play status or rating: theirs to say, whatever their role."""
    if target is None:
        raise _stale()
    said: dict[str, Any] = {}
    for name, field in FIELDS.items():
        if field.level == entry["level"]:
            said |= field.patch(result(entry, name, field.read(target)))
    work_id = UUID(entry["work_id"])
    if entry["level"] == "rating":
        if said["rating"] is None:
            ratings.clear_rating(user, work_id)
        else:
            ratings.set_rating(user, work_id, said["rating"])
    elif said["status"] == UNPLAYED:
        states.clear_state(user, work_id, UUID(entry["platform_id"]))
    else:
        states.set_state(user, work_id, UUID(entry["platform_id"]), PlayStateIn(**said))


def _existing(
    model: Any, values: Values, library: Library, made: dict[tuple[type[Model], str], str]
) -> Values:
    """Values with an id each: a new person or place is added, once however often it's used."""
    found: Values = []
    for value in values:
        if value["id"] is None:
            key = (model, value["name"].casefold())
            if key not in made:
                there = model.objects.filter(library=library, name__iexact=value["name"]).first()
                entry = there or model.objects.create(library=library, name=value["name"])
                made[key] = str(entry.pk)
            value = {"id": made[key], "name": value["name"]}
        found.append(value)
    return found
