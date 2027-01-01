"""Reading items: full-text-ish search across all fields, filters, sorting."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from uuid import UUID

from django.db.models import Q, QuerySet

from apps.accounts.models import User
from apps.catalog.selectors.terms import genres_named
from apps.play.selectors.states import played
from apps.providers.services import gtin

from ..models import Item, Library
from .conditions import FACT_FIELDS, Condition, satisfies
from .grouping import matches
from .sorting import parse_sort, sort_items

RELATED = (
    "release__work",
    "release__platform__manufacturer",
    "release__publisher",
    "location__parent__parent__parent",
    "owner",
)

# What an item carries besides its own row and RELATED, and the fields that read it. A
# list is filtered and sorted over the whole library, so that pass loads only what the
# request's fields read; everything is loaded for the page that is sent (`complete`).
# A field missing here still works – it reads its relation per item, slowly.
RELATIONS: dict[str, frozenset[str]] = {
    "release__work__genres": frozenset({"game.genres"}),
    "release__work__developers": frozenset({"game.developers"}),
    "release__developers": frozenset({"release.developers"}),
    "release__work__series": frozenset({"game.series"}),
    "release__work__franchises": frozenset({"game.franchises"}),
    "release__work__facts": frozenset(FACT_FIELDS),
    "release__barcodes": frozenset({"release.barcodes"}),
    "loans__borrower": frozenset({"loan.to", "loan.overdue", "loan.since", "loan.due"}),
    "tags": frozenset({"copy.tags"}),
}


def base_queryset(library: Library) -> QuerySet[Item]:
    """Items with everything an `ItemOut` shows."""
    return (
        Item.objects.filter(library=library).select_related(*RELATED).prefetch_related(*RELATIONS)
    )


def _reading(library: Library, fields: Iterable[str]) -> QuerySet[Item]:
    """Items with only the relations `fields` read."""
    wanted = set(fields)
    relations = [name for name, readers in RELATIONS.items() if readers & wanted]
    return (
        Item.objects.filter(library=library).select_related(*RELATED).prefetch_related(*relations)
    )


def mark_played(user: User, items: Sequence[Item]) -> None:
    """Say on each copy how far `user` is with its game (`Item.played`, one query for all):
    what the `play.*` fields and `ItemOut.played` read."""
    found = played(user, {(item.release.work_id, item.release.platform_id) for item in items})
    for item in items:
        item.played = found[item.release.work_id, item.release.platform_id]


def get_item(library: Library, user: User, pk: UUID) -> Item:
    """One copy as an `ItemOut` shows it to `user`."""
    item = base_queryset(library).get(pk=pk)
    mark_played(user, [item])
    return item


def complete(library: Library, items: Sequence[Item], user: User | None = None) -> list[Item]:
    """The same items in the same order, loaded with everything (`base_queryset`): for the
    page of a list found with `list_items(reads=…)`. One that was deleted meanwhile drops out."""
    loaded = {item.pk: item for item in base_queryset(library).filter(pk__in={i.pk for i in items})}
    page = [loaded[item.pk] for item in items if item.pk in loaded]
    if user is not None:
        mark_played(user, page)
    return page


# What a search tells of places, people and notes just by finding something.
PRIVATE_LOOKUPS = (
    "location__name",
    "location__parent__name",
    "owner__name",
    "notes",
)
# Who borrowed a copy, now or once: never for a library's viewers (services.visibility).
LOAN_LOOKUPS = ("loans__borrower__name",)


def search_q(query: str, *, private: bool = True, loans: bool = True) -> Q:
    """Every word must match at least one field (title, platform, company, genre, barcode …
    and, with `private`, location, owner and notes; with `loans` also who borrowed it)."""
    condition = Q()
    for word in query.split():
        fields = Q()
        for lookup in (
            "title",
            "release__work__title",
            "release__title",
            "release__edition",
            "release__product_code",
            "release__age_rating",
            "release__work__series__name",
            "release__work__franchises__name",
            "tags__name",
            "release__platform__name",
            "release__platform__short_name",
            "release__platform__manufacturer__name",
            "release__publisher__name",
            "release__work__developers__name",
            "release__developers__name",
            "release__region",
            *(PRIVATE_LOOKUPS if private else ()),
            *(LOAN_LOOKUPS if private and loans else ()),
        ):
            fields |= Q(**{f"{lookup}__icontains": word})
        fields |= Q(release__work__genres__in=genres_named(word))
        code = gtin.normalize(word)
        if code:
            fields |= Q(release__barcodes__code=code)
        condition &= fields
    return condition


def list_items(
    library: Library,
    *,
    query: str = "",
    filters: dict[str, list[str]] | None = None,
    sort: str = "game.title",
    sortable: set[str] | None = None,
    conditions: list[Condition] | None = None,
    any_of: bool = False,
    reads: Iterable[str] | None = None,
    user: User | None = None,
    search_private: bool = True,
    search_loans: bool = True,
) -> list[Item]:
    """The library's items that match, sorted. With `reads` – the fields the caller reads
    from the result beyond filters, conditions and sort – the items carry only what those
    fields need: build a tree from them, or send a page of them through `complete`. The
    `play.*` fields are `user`'s own: without one every copy counts as unplayed. Without
    `search_private` the query doesn't look at places, people and notes; without
    `search_loans` not at borrowers (a viewer would learn who had which copy)."""
    levels = parse_sort(sort, sortable)
    fields = {*(reads or ()), *(filters or {}), *(c.field for c in conditions or [])}
    fields |= {key for key, _desc in levels}
    queryset = base_queryset(library) if reads is None else _reading(library, fields)
    if query.strip():
        matching = search_q(query, private=search_private, loans=search_loans)
        ids = Item.objects.filter(library=library).filter(matching).values("pk")
        queryset = queryset.filter(pk__in=ids)
    loaded = list(queryset)
    reads_play = reads is None or any(key.startswith("play.") for key in fields)
    if user is not None and reads_play:
        mark_played(user, loaded)
    items = [
        item
        for item in loaded
        if matches(item, filters or {}) and satisfies(item, conditions or [], any_of)
    ]
    return sort_items(items, levels)
