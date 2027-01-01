"""Saved views of a library: checking what one says, making, changing and sharing them."""

from __future__ import annotations

import re

from django.utils.translation import gettext as _
from ninja.errors import HttpError

from apps.accounts.models import User

from ..models import Library, SavedView
from ..schemas import OverviewIn, OverviewPatch
from ..selectors.conditions import parse_conditions
from ..selectors.filters import check_fields
from ..selectors.sorting import parse_sort
from .access import role_in

FIELD_KEY = re.compile(r"^[a-z]+\.[a-z_]{1,40}$")
PRESENTATIONS = {"grid", "list", "table", "detail"}


def check(
    group_by: list[str] | None,
    filters: list[str] | None,
    sort: str | None,
    fields: dict[str, list[str]] | None = None,
    section: str | None = None,
) -> None:
    """400 for a nesting, filter, sort order or field list that isn't one."""
    check_fields(list(group_by or []) + ([section] if section else []))
    parse_conditions(filters or [])
    # Display fields live in the frontend's registry; unknown keys are simply not shown.
    for presentation, keys in (fields or {}).items():
        if (
            presentation not in PRESENTATIONS
            or len(keys) > 40
            or not all(FIELD_KEY.match(key) for key in keys)
        ):
            raise HttpError(400, _("Invalid fields."))
    if sort is not None:
        parse_sort(sort)


def _require_sharing(library: Library, user: User) -> None:
    if role_in(library, user) not in ("owner", "editor"):
        raise HttpError(403, _("Only the owner and editors of a library can share views."))


def create(library: Library, user: User, data: OverviewIn) -> SavedView:
    """A view of the library for this person, whatever their role."""
    check(data.group_by, data.filters, data.sort, data.fields, data.section)
    if not data.name.strip():
        raise HttpError(400, _("A name is required."))
    if data.shared:
        _require_sharing(library, user)
    return SavedView.objects.create(library=library, user=user, **data.model_dump())


def _require_own(overview: SavedView, user: User) -> None:
    if overview.user_id != user.pk:
        raise HttpError(403, _("Only the person who made this view can change it."))


def update(overview: SavedView, user: User, data: OverviewPatch) -> None:
    """Changes one's own view. Somebody else's stays as it is, but the library's owner may
    end the sharing."""
    changes = {k: v for k, v in data.model_dump(exclude_unset=True).items() if v is not None}
    if changes != {"shared": False} or role_in(overview.library, user) != "owner":
        _require_own(overview, user)
    if changes.get("shared"):
        _require_sharing(overview.library, user)
    check(data.group_by, data.filters, data.sort, data.fields, data.section)
    for name, value in changes.items():
        setattr(overview, name, value)
    overview.save()


def delete(overview: SavedView, user: User) -> None:
    _require_own(overview, user)
    overview.delete()


def hide(overview: SavedView, user: User, hidden: bool) -> None:
    """Takes a shared view out of this person's sidebar, or puts it back."""
    if hidden and overview.user_id != user.pk:
        overview.hidden_by.add(user)
    else:
        overview.hidden_by.remove(user)
