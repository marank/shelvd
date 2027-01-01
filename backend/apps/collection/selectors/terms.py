"""The catalog's terms and platforms as a library sees them: only what its copies have, and
on their pages the copies instead of the games. Sold copies don't count."""

from __future__ import annotations

from collections import Counter

from django.db.models import Count, Q, QuerySet

from apps.catalog.models import Company, Franchise, Genre, Platform
from apps.catalog.selectors.terms import (
    MODELS,
    PlatformGames,
    Term,
    TermDetail,
    TermKind,
    TermRefOut,
    TermWork,
    named,
    related_terms,
    term_page,
)

from ..models import Item, Library
from ..models.choices import ItemStatus
from .grouping import sort_title

# Where a copy has its terms from. A company made the game, worked on the release or
# published it.
PATHS: dict[TermKind, tuple[str, ...]] = {
    "companies": ("release__work__developers", "release__developers", "release__publisher"),
    "genres": ("release__work__genres",),
    "series": ("release__work__series",),
    "franchises": ("release__work__franchises",),
}


def _copies(library: Library) -> QuerySet[Item]:
    return Item.objects.filter(library=library, status=ItemStatus.OWNED).order_by()


def _uses(library: Library, kind: TermKind) -> Counter[object]:
    """On how many copies each term is – once per copy, however often it's named there."""
    pairs: set[tuple[object, object]] = set()
    for path in PATHS[kind]:
        pairs.update(_copies(library).exclude(**{path: None}).values_list(path, "pk"))
    return Counter(term for term, _copy in pairs)


def terms(library: Library, kind: TermKind, query: str = "") -> list[Term]:
    """The terms its copies have, by name, each with its number of copies as `uses`."""
    uses = _uses(library, kind)
    found = [
        term
        for term in MODELS[kind].objects.filter(named(kind, query.strip())).order_by("name")
        if term.pk in uses
    ]
    for term in found:
        term.uses = uses[term.pk]  # type: ignore[union-attr]  # as search_terms annotates it
    return found


def _shown(library: Library, which: Q) -> list[Item]:
    """The copies with what their entries and `related_terms` read, oldest game first."""
    items = (
        _copies(library)
        .filter(which)
        .distinct()
        .select_related("release__work", "release__platform__manufacturer")
        .prefetch_related(
            "release__work__genres",
            "release__work__series",
            "release__work__franchises",
            "release__work__developers",
        )
    )
    return sorted(items, key=lambda i: (i.release.year or 9999, sort_title(i.title_to_sort), i.pk))


def _entry(item: Item) -> TermWork:
    release = item.release
    return {
        "id": release.work_id,
        "item_id": item.pk,
        "title": item.display_title,
        "year": release.year,
        "cover_url": item.cover_url,
        "cover_aspect": item.cover_aspect,
        "cover_from_game": bool(not item.shown.cover and release.work.cover),
        "manufacturer": release.platform.maker,
        "platforms": [release.platform],
    }


def _having(refs: list[TermRefOut], uses: Counter[object]) -> list[TermRefOut]:
    return [ref for ref in refs if ref["id"] in uses]


def term_detail(library: Library, term: Term) -> TermDetail:
    """A term's page with the library's copies; its series and subsidiaries are those the
    library has something of."""
    published: list[Item] = []
    if isinstance(term, Company):
        made = Q(release__work__developers=term) | Q(release__developers=term)
        items = _shown(library, made)
        published = _shown(library, Q(release__publisher=term))
    elif isinstance(term, Genre):
        items = _shown(library, Q(release__work__genres=term))
    elif isinstance(term, Franchise):
        items = _shown(library, Q(release__work__franchises=term))
    else:
        items = _shown(library, Q(release__work__series=term))
    every = {item.pk: item for item in [*items, *published]}.values()
    page = term_page(
        term,
        works=[_entry(item) for item in items],
        published=[_entry(item) for item in published],
        related=related_terms(term, (item.release.work for item in every)),
    )
    if page["parts"]:
        page["parts"] = _having(page["parts"], _uses(library, "series"))
    if page["company"] and page["company"]["subsidiaries"]:
        company = page["company"]
        company["subsidiaries"] = _having(company["subsidiaries"], _uses(library, "companies"))
    return page


def platforms(library: Library) -> QuerySet[Platform]:
    """The platforms it has copies for, `game_count` being how many."""
    own = Q(releases__items__library=library, releases__items__status=ItemStatus.OWNED)
    return (
        Platform.objects.select_related("manufacturer")
        .annotate(game_count=Count("releases__items", filter=own, distinct=True))
        .filter(game_count__gt=0)
    )


def platform_copies(library: Library, platform: Platform) -> PlatformGames:
    items = _shown(library, Q(release__platform=platform))
    return {
        "works": [_entry(item) for item in items],
        "related": related_terms(platform, (item.release.work for item in items)),
    }
