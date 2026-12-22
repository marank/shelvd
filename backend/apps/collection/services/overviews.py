"""Saved views of a library: checking what one says, and making one."""

from __future__ import annotations

import re

from django.utils.translation import gettext as _
from ninja.errors import HttpError

from apps.accounts.models import User

from ..models import Library, Overview
from ..schemas import OverviewIn
from ..selectors.conditions import parse_conditions
from ..selectors.filters import check_fields
from ..selectors.sorting import parse_sort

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


def create(library: Library, user: User, data: OverviewIn) -> Overview:
    """A view of the library for this person – theirs alone, whatever their role."""
    check(data.group_by, data.filters, data.sort, data.fields, data.section)
    if not data.name.strip():
        raise HttpError(400, _("A name is required."))
    return Overview.objects.create(library=library, user=user, **data.model_dump())
