"""The fields that can be changed: on which level each sits, how it is read from an entry
and what of the editor's request it becomes.

Every value is a list of `Value`s – none, one or several –, so setting, adding, removing
and clearing work the same for all of them.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import date
from typing import Any, Literal, TypedDict

from django.conf import settings
from django.db.models import Model

from apps.catalog.models import (
    Company,
    DatePrecision,
    Franchise,
    Genre,
    Platform,
    Series,
)
from apps.collection.models import Location, Person

# "play" and "rating" are the asking person's own: how far they are with a game on a
# platform, and what they think of the game. They are no part of catalog or library.
Level = Literal["work", "release", "item", "play", "rating"]
UNPLAYED = "unplayed"
YES = "yes"


class Value(TypedDict):
    id: str | None  # what it refers to; None for plain values and for what is yet to be made
    name: str


type Values = list[Value]


@dataclass(frozen=True)
class ChangeField:
    name: str  # as the tool calls it
    level: Level
    read: Callable[[Any], Values]
    patch: Callable[[Values], dict[str, Any]]
    refers_to: type[Model] | None = None
    clearable: bool = True


def plain(*values: object) -> Values:
    return [{"id": None, "name": str(value)} for value in values if value not in (None, "")]


def linked(*entries: Any) -> Values:
    return [
        {"id": str(entry.pk), "name": getattr(entry, "label", "") or str(entry)}
        for entry in entries
        if entry is not None
    ]


def _ref(value: Value) -> dict[str, str]:
    return {"id": value["id"]} if value["id"] else {"name": value["name"]}


def _text(
    level: Level, name: str, key: str = "", needed: bool = False, attr: str = ""
) -> ChangeField:
    """`key`: what the API calls it, `attr`: the model, where these differ."""
    key = key or name
    return ChangeField(
        name,
        level,
        lambda entry: plain(getattr(entry, attr or key)),
        lambda values: {key: values[0]["name"] if values else ""},
        clearable=not needed,
    )


def _summary(code: str) -> ChangeField:
    """What the game is about, in one language."""
    return ChangeField(
        f"summary_{code}",
        "work",
        lambda work: plain(work.summaries.get(code)),
        lambda values: {"summaries": {code: values[0]["name"] if values else ""}},
    )


def merged(patch: dict[str, Any], more: dict[str, Any]) -> dict[str, Any]:
    """Both patches as one; the descriptions of several languages come together."""
    both = {**patch, **more}
    if "summaries" in patch and "summaries" in more:
        both["summaries"] = {**patch["summaries"], **more["summaries"]}
    return both


def _optional(level: Level, name: str) -> ChangeField:
    """A number, amount, date or choice: null when there is none."""
    return ChangeField(
        name,
        level,
        lambda entry: plain(getattr(entry, name)),
        lambda values: {name: values[0]["name"] if values else None},
    )


def _names(level: Level, name: str, key: str) -> ChangeField:
    return ChangeField(
        name,
        level,
        lambda entry: plain(*getattr(entry, key)),
        lambda values: {key: [value["name"] for value in values]},
    )


def _terms(level: Level, name: str, model: type[Model], attr: str = "") -> ChangeField:
    return ChangeField(
        name,
        level,
        lambda entry: linked(*getattr(entry, attr or name).all()),
        lambda values: {name: [_ref(value) for value in values]},
        model,
    )


def _link(level: Level, name: str, model: type[Model], needed: bool = False) -> ChangeField:
    return ChangeField(
        name,
        level,
        lambda entry: linked(getattr(entry, name)),
        lambda values: {f"{name}_id": values[0]["id"] if values else None},
        model,
        clearable=not needed,
    )


# How a release date is written, by how exact it is.
PERIODS = {
    DatePrecision.DAY: r"(\d{4})-(\d\d)-(\d\d)",
    DatePrecision.MONTH: r"(\d{4})-(\d\d)",
    DatePrecision.QUARTER: r"(\d{4})-Q([1-4])",
    DatePrecision.HALF: r"(\d{4})-H([12])",
    DatePrecision.YEAR: r"(\d{4})",
}


def write_period(precision: str, start: date | None) -> str:
    if precision == DatePrecision.TBA:
        return "tba"
    if start is None:
        return ""
    week = start.isocalendar()
    return {
        DatePrecision.WEEK.value: f"{week.year}-W{week.week:02}",
        DatePrecision.MONTH.value: f"{start:%Y-%m}",
        DatePrecision.QUARTER.value: f"{start:%Y}-Q{(start.month + 2) // 3}",
        DatePrecision.HALF.value: f"{start:%Y}-H{1 if start.month < 7 else 2}",
        DatePrecision.YEAR.value: f"{start:%Y}",
    }.get(precision, start.isoformat())


def read_period(text: str) -> tuple[str, date | None]:
    """Precision and first day; ValueError if it can't be read."""
    text = text.strip().upper()
    if text == "TBA":
        return DatePrecision.TBA.value, None
    for precision, pattern in PERIODS.items():
        if found := re.fullmatch(pattern, text):
            year, *rest = (int(part) for part in found.groups())
            step = {DatePrecision.QUARTER: 3, DatePrecision.HALF: 6}.get(precision, 1)
            month = (rest[0] - 1) * step + 1 if rest else 1
            return precision.value, date(year, month, rest[1] if len(rest) > 1 else 1)
    raise ValueError(text)


def _period(level: Level, name: str, precision_name: str) -> ChangeField:
    """A date with its precision, written as one value."""

    def patch(values: Values) -> dict[str, Any]:
        unknown = (DatePrecision.DAY.value, None)
        precision, start = read_period(values[0]["name"]) if values else unknown
        return {precision_name: precision, name: start}

    return ChangeField(
        name,
        level,
        lambda entry: plain(write_period(getattr(entry, precision_name), getattr(entry, name))),
        patch,
    )


FIELDS: dict[str, ChangeField] = {
    field.name: field
    for field in (
        _text("work", "title", needed=True),
        _terms("work", "genres", Genre),
        _terms("work", "developers", Company),
        _terms("work", "series", Series),
        _terms("work", "franchises", Franchise),
        _names("work", "modes", "game_modes"),
        _names("work", "perspectives", "perspectives"),
        _period("work", "first_release_date", "first_release_precision"),
        *(_summary(code) for code, _name in settings.LANGUAGES),
        _text("release", "release_title", "title"),
        _link("release", "platform", Platform, needed=True),
        _text("release", "region", needed=True),
        _text("release", "edition"),
        ChangeField(
            "publisher",
            "release",
            lambda release: linked(release.publisher),
            lambda values: {"publisher": _ref(values[0]) if values else None},
            Company,
        ),
        _terms("release", "release_developers", Company, "developers"),
        _period("release", "release_date", "release_precision"),
        _text("release", "age_rating"),
        _text("release", "product_code"),
        _optional("release", "release_number"),
        _optional("release", "players_offline"),
        _optional("release", "players_online"),
        _text("item", "copy_title", "title_override", attr="title"),
        _text("item", "format", needed=True),
        _text("item", "status", needed=True),
        _optional("item", "condition"),
        _optional("item", "completeness"),
        _link("item", "location", Location),
        _link("item", "owner", Person),
        _optional("item", "acquired_on"),
        _optional("item", "purchase_price"),
        _optional("item", "current_value"),
        ChangeField(
            "tags",
            "item",
            lambda item: plain(*sorted(tag.name for tag in item.tags.all())),
            lambda values: {"tags": [value["name"] for value in values]},
        ),
        _text("item", "notes"),
        ChangeField(
            "play_status",
            "play",
            lambda own: plain(own.state.status if own.state else UNPLAYED),
            lambda values: {"status": values[0]["name"] if values else UNPLAYED},
            clearable=False,
        ),
        ChangeField(
            "finished_on",
            "play",
            lambda own: plain(own.state.finished_on if own.state else None),
            lambda values: {"finished_on": values[0]["name"] if values else None},
        ),
        ChangeField(
            "completed_100_percent",
            "play",
            lambda own: plain(YES if own.state and own.state.completed else None),
            lambda values: {"completed": bool(values)},
        ),
        ChangeField(
            "my_rating",
            "rating",
            lambda own: plain(own.rating),
            lambda values: {"rating": int(values[0]["name"]) if values else None},
        ),
    )
}
# Shared by every library: what a model may be told the present value of.
# The person's own play status and rating too: the other tools tell those as well.
PUBLIC = {name for name, field in FIELDS.items() if field.level != "item"}
# One value per game or copy: the same for several of them is a mistake.
SINGULAR = {
    "title", "release_title", "copy_title", "product_code", "release_number",
    *(f"summary_{code}" for code, _name in settings.LANGUAGES),
}  # fmt: skip


def same(one: Values, other: Values) -> bool:
    def key(values: Iterable[Value]) -> list[str]:
        return sorted(value["id"] or value["name"] for value in values)

    return key(one) == key(other)
