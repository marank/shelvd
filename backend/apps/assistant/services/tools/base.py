"""What every tool is made of: the context it runs in, its description, small helpers."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from decimal import Decimal
from typing import Any
from uuid import UUID

from django.db.models import Q

from apps.accounts.models import User
from apps.collection.models import Item, ItemStatus, Library
from apps.collection.selectors.grouping import FIELDS, NONE_KEY

from ...schemas import ToolInput

MAX_ENTRIES = 100


class ToolError(Exception):
    """The call can't be answered as asked; the message tells the model how to ask again."""


@dataclass(frozen=True)
class Context:
    user: User
    libraries: list[Library]  # what this call may read
    # The person let this access see some of their libraries only: then nothing that belongs
    # to another one shows, not even in what is theirs alone (lists, wishlist, history).
    narrowed: bool = False
    # Where shelvd is reached, for links to it; "" where the answer needs none.
    base_url: str = ""


@dataclass(frozen=True)
class Tool:
    name: str
    title: str
    description: str
    input: type[ToolInput]
    run: Callable[[Context, Any], dict[str, Any]]
    read_only: bool = True
    # Replaces what was there (a client may want to ask the person first).
    destructive: bool = False


def find_library(ctx: Context, wanted: str | None) -> Library:
    if not ctx.libraries:
        raise ToolError("There is no library to read.")
    if wanted is None:
        if len(ctx.libraries) == 1:
            return ctx.libraries[0]
        names = ", ".join(f'"{library.name}"' for library in ctx.libraries)
        raise ToolError(f"There are several libraries, name one: {names}.")
    key = wanted.strip().lower()
    for library in ctx.libraries:
        if key in (str(library.pk), library.name.lower()):
            return library
    raise ToolError(f'No library "{wanted}". Call list_libraries to see them.')


def labels(item: Item, field: str) -> list[str]:
    return [value.label for value in FIELDS[field](item) if value.key != NONE_KEY]


def matches(wanted: Iterable[str] | None, have: Iterable[str]) -> bool:
    """No wish, or one of the wished names is (part of) one the game has, any case."""
    if not wanted:
        return True
    names = [name.lower() for name in have]
    return any(w.strip().lower() in name for w in wanted if w.strip() for name in names)


def number(value: Decimal | None) -> float | None:
    return float(value) if value is not None else None


def elsewhere(ctx: Context, field: str) -> Q:
    """Entries tied to a library a narrowed access may not see."""
    return Q(**{f"{field}__isnull": False}) & ~Q(**{f"{field}__in": ctx.libraries})


def owned_works(libraries: Iterable[Library]) -> set[UUID]:
    """The games these libraries hold a copy of."""
    return set(
        Item.objects.filter(library__in=list(libraries), status=ItemStatus.OWNED).values_list(
            "release__work_id", flat=True
        )
    )
