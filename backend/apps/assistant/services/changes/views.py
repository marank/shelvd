"""A saved view as part of a proposal: what a model asked for, turned into the views' own
filters – names into the keys they are stored by –, shown to the person and added for them
when they apply it. The model learns nothing from it: not how many copies it shows, and
no field about people, places, loans, money or notes is taken at all."""

from __future__ import annotations

from typing import Any

from ninja.errors import HttpError

from apps.accounts.models import User
from apps.collection.models import Layout, Library, SavedView
from apps.collection.schemas import OverviewIn
from apps.collection.selectors.conditions import KEY_FIELDS, parse_condition, parse_conditions
from apps.collection.selectors.grouping import FIELDS, NONE_KEY
from apps.collection.selectors.items import list_items
from apps.collection.selectors.sorting import SORT_KEYS
from apps.collection.services import overviews

from ...models import ChangeSet, ChangeStatus
from ...schemas.changes import FILTER_FIELDS, ViewFilter, ViewInput, open_fields

OPS = {
    "one_of": "=", "none_of": "!=", "contains": "~", "not_contains": "!~",
    "at_least": ">=", "at_most": "<=", "present": "?", "empty": "!?",
}  # fmt: skip
SORT_FIELDS = open_fields(SORT_KEYS)
GROUP_FIELDS = open_fields(FIELDS)
MAX_NAMED = 12

type View = dict[str, Any]


class UnclearError(Exception):
    """What the model has to put right or ask the person about."""


def _fields(given: list[str], known: list[str], what: str) -> list[str]:
    for key in given:
        if key.lstrip("-") not in known:
            raise UnclearError(f'A view can\'t {what} "{key}". It can: {", ".join(known)}.')
    return given


def _keys(library: Library, user: User, said: ViewFilter) -> tuple[list[str], list[str]]:
    """The names as the keys the library's copies carry, and as they read there."""
    there = {
        value.key: value.label
        for item in list_items(library, user=user, reads=[said.field])
        for value in FIELDS[said.field](item)
        if value.key != NONE_KEY
    }
    by_name = {name.casefold(): key for key, name in there.items()} | {
        key.casefold(): key for key in there
    }
    keys = []
    for name in said.values:
        key = by_name.get(name.strip().casefold())
        if key is None:
            known = ", ".join(sorted(there.values(), key=str.casefold)[:MAX_NAMED])
            raise UnclearError(
                f'No {said.field} "{name}" in this library. There {"is" if known else "is none"}'
                f"{': ' + known if known else ''}."
            )
        keys.append(key)
    return list(dict.fromkeys(keys)), [there[key] for key in dict.fromkeys(keys)]


def _filter(library: Library, user: User, said: ViewFilter) -> tuple[str, dict[str, Any]]:
    """One filter as the views store it, and as the person reads it."""
    if said.field not in FILTER_FIELDS:
        raise UnclearError(
            f'A view from here can\'t filter by "{said.field}" – views about people, places, '
            f"loans, money and notes are made in shelvd itself. Fields: {', '.join(FILTER_FIELDS)}."
        )
    op, values = OPS[said.op], [value.strip() for value in said.values if value.strip()]
    if op in ("?", "!?"):
        text, values = f"{said.field}{op}", []
    elif not values:
        raise UnclearError(f"The filter on {said.field} ({said.op}) needs a value.")
    elif op in ("=", "!=") and said.field in KEY_FIELDS:
        keys, values = _keys(library, user, said)
        text = f"{said.field}{op}{'|'.join(keys)}"
    else:
        text, values = f"{said.field}{op}{values[0]}", values[:1]
    try:
        parse_condition(text)
    except HttpError:
        raise UnclearError(
            f"{said.field} can't be filtered with {said.op} {said.values}: one_of/none_of "
            "take names, contains text, at_least/at_most a number or a date (YYYY-MM-DD)."
        ) from None
    return text, {"field": said.field, "op": op, "values": values}


def draft(library: Library, user: User, said: ViewInput) -> View:
    """The view as it is kept with the proposal; `UnclearError` for what isn't one."""
    name = said.name.strip()
    if not name:
        raise UnclearError("The view needs a name.")
    filters = [_filter(library, user, one) for one in said.filters]
    return {
        "name": name,
        "filters": [text for text, _told in filters],
        "told": [told for _text, told in filters],
        "match": said.match,
        "sort": ",".join(_fields(said.sort or ["game.title"], SORT_FIELDS, "sort by")),
        "group_by": _fields(said.group_by or [], GROUP_FIELDS, "group by"),
        "layout": said.layout or Layout.GRID.value,
    }


def shown(change_set: ChangeSet) -> dict[str, Any] | None:
    """The view as the person sees it; while it waits, with how much it shows right now."""
    view: View | None = change_set.view
    if view is None:
        return None
    count = None
    if change_set.status == ChangeStatus.OPEN:
        found = list_items(
            change_set.library,
            conditions=parse_conditions(view["filters"]),
            any_of=view["match"] == "any",
            user=change_set.user,
        )
        count = len(found)
    return {
        "name": view["name"],
        "filters": view["told"],
        "match": view["match"],
        "sort": view["sort"].split(","),
        "group_by": view["group_by"],
        "layout": view["layout"],
        "count": count,
        "overview_id": view.get("overview_id"),
    }


def add(change_set: ChangeSet, user: User) -> View:
    """Adds the view for the person; the proposal remembers which one it became."""
    view: View = change_set.view
    made: SavedView = overviews.create(
        change_set.library,
        user,
        OverviewIn(
            name=view["name"],
            filters=view["filters"],
            match=view["match"],
            sort=view["sort"],
            group_by=view["group_by"],
            layout=view["layout"],
            position=SavedView.objects.filter(library=change_set.library, user=user).count(),
        ),
    )
    return {**view, "overview_id": str(made.pk)}
