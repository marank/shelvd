"""What a proposal would change, compared with what is there at this moment."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from django.utils.translation import gettext as _
from ninja.errors import HttpError

from apps.accounts.models import User
from apps.catalog.models import Release, Work
from apps.collection.models import Item
from apps.collection.services.access import get_library

from ...models import ChangeSet, ChangeStatus
from . import views
from .entries import Entry, Own, Target, fields_of, load, result
from .fields import FIELDS, ChangeField, Values, same


@dataclass(frozen=True)
class Preview:
    id: UUID
    status: str
    library: str
    applied_at: Any
    version: str
    entries: list[dict[str, Any]]
    library_id: UUID | None = None
    view: dict[str, Any] | None = None  # a saved view it adds (views.shown)


def find(user: User, change_set_id: UUID) -> ChangeSet:
    """The person's own proposal; 404 for anybody else's."""
    found = ChangeSet.objects.select_related("library").filter(pk=change_set_id, user=user).first()
    if found is None:
        raise HttpError(404, _("These changes don't exist (any more)."))
    check_access(user, found)
    return found


def check_access(user: User, change_set: ChangeSet) -> None:
    """It shows what copies hold – people, places, prices –, which only editors see."""
    if any(entry["level"] == "item" for entry in change_set.entries):
        get_library(user, change_set.library_id, need="editor")


def _shown(field: ChangeField, values: Values) -> list[dict[str, Any]]:
    return [
        {"name": v["name"], "is_new": field.refers_to is not None and v["id"] is None}
        for v in values
    ]


def _entry(entry: Entry, target: Target) -> dict[str, Any] | None:
    """None if everything already is as proposed."""
    fields = []
    for name in fields_of(entry):
        field = FIELDS[name]
        old = field.read(target)
        new = result(entry, name, old)
        if not same(old, new):
            fields.append({"name": name, "old": _shown(field, old), "new": _shown(field, new)})
    if not fields:
        return None
    if isinstance(target, Own):
        return {
            "id": entry["id"],
            "level": entry["level"],
            "work_id": entry["work_id"],
            "title": target.work.title,
            # Kept along, so that what the line is about is found again (looks).
            **({"platform_id": str(target.platform.pk)} if target.platform else {}),
            "platform": target.platform.name if target.platform else "",
            "region": "",
            "edition": "",
            "fields": fields,
        }
    release = target.release if isinstance(target, Item) else target
    title = target.title if isinstance(target, Work) else target.display_title
    return {
        "id": entry["id"],
        "level": entry["level"],
        "work_id": entry["work_id"],
        "title": title,
        "platform": release.platform.name if isinstance(release, Release) else "",
        "region": release.region if isinstance(release, Release) else "",
        "edition": release.edition if isinstance(release, Release) else "",
        "fields": fields,
    }


def preview(change_set: ChangeSet) -> Preview:
    if change_set.status == ChangeStatus.OPEN:
        targets = load(change_set.entries, change_set.user)
        shown = [
            line
            for entry in change_set.entries
            if entry["id"] in targets and (line := _entry(entry, targets[entry["id"]])) is not None
        ]
    else:
        shown = change_set.applied
    # The view counts as seen by what it is, not by how much it shows at the moment.
    seen: Any = shown if change_set.view is None else [shown, change_set.view]
    return Preview(
        id=change_set.pk,
        status=change_set.status,
        library=change_set.library.name,
        applied_at=change_set.applied_at,
        version=hashlib.sha256(json.dumps(seen, sort_keys=True).encode()).hexdigest()[:32],
        entries=shown,
        library_id=change_set.library_id,
        view=views.shown(change_set),
    )
