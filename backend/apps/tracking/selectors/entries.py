"""What the wishlist shows: one entry per game with every platform it is wanted for.

Stored is one `WishlistEntry` per release. Those of a game that is only wished for are one entry
as long as they come out at the same time – or are all out – and nothing else tells them
apart. What is ordered or bought is one platform's, so it is an entry of its own. Worked out
on reading: a version that is delayed leaves the entry, one that catches up joins it.
"""

from __future__ import annotations

from collections.abc import Hashable, Iterable
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from apps.accounts.models import User
from apps.catalog.models import DatePrecision, Release
from apps.collection.models import Library

from ..models import WishlistEntry, WishStatus

# What the platforms of one entry have in common.
SHARED = ("library_id", "shop", "price", "ordered_on", "notes")


@dataclass
class Entry:
    rows: list[WishlistEntry]  # the oldest first: it gives the entry its id
    # Set per request by the API.
    is_mine: bool = True
    owned_in: list[Library] = field(default_factory=list)
    private: bool = False  # someone else's: not where, for how much or why

    @property
    def lead(self) -> WishlistEntry:
        return self.rows[0]

    @property
    def id(self) -> UUID:
        return self.lead.pk

    @property
    def release(self) -> Release:
        return self.lead.release

    @property
    def releases(self) -> list[Release]:
        return [row.release for row in self.rows]

    @property
    def user(self) -> User:
        return self.lead.user

    @property
    def status(self) -> str:
        return self.lead.status

    @property
    def library(self) -> Library | None:
        return self.lead.library

    @property
    def shop(self) -> str:
        return "" if self.private else self.lead.shop

    @property
    def price(self) -> Decimal | None:
        return None if self.private else self.lead.price

    @property
    def ordered_on(self) -> date | None:
        return None if self.private else self.lead.ordered_on

    @property
    def notes(self) -> str:
        return "" if self.private else self.lead.notes

    @property
    def created_at(self) -> datetime:
        return self.lead.created_at


def moment(release: Release) -> Hashable:
    """When it comes out, as far as that tells versions apart: what is out is out."""
    unknown = release.release_date is None and release.release_precision != DatePrecision.TBA
    if release.is_released or unknown:  # a date nobody knows doesn't make it one to come
        return "out"
    return release.release_precision, release.release_date


def _key(row: WishlistEntry) -> Hashable:
    if row.status != WishStatus.WATCHING:
        return row.pk
    shared = tuple(getattr(row, name) for name in SHARED)
    return row.user_id, row.release.work_id, moment(row.release), shared


def entries_of(rows: Iterable[WishlistEntry]) -> list[Entry]:
    """The entries these make up, by release date."""
    groups: dict[Hashable, list[WishlistEntry]] = {}
    for row in sorted(rows, key=lambda row: (row.created_at, row.pk)):
        groups.setdefault(_key(row), []).append(row)
    entries = [Entry(group) for group in groups.values()]
    return sorted(entries, key=lambda entry: (entry.release.sort_date, entry.created_at))


def entry_with(rows: Iterable[WishlistEntry], pk: UUID) -> Entry | None:
    """The entry one of these belongs to, whichever of its platforms `pk` is."""
    found = (entry for entry in entries_of(rows) if any(row.pk == pk for row in entry.rows))
    return next(found, None)
