"""Suggestions while picking a term or typing an edition: names that start with the query
first, then those containing it; ties by how often they're used."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from typing import Literal, TypedDict, cast

from django.db.models import Case, Count, IntegerField, Q, QuerySet, Value, When
from django.db.models.expressions import Expression

from apps.core.services.language import description_for

from ..models import Company, Franchise, Genre, Platform, Release, Series, Work

TermKind = Literal["companies", "genres", "series", "franchises"]
Term = Company | Genre | Series | Franchise
MODELS: dict[TermKind, type[Term]] = {
    "companies": Company,
    "genres": Genre,
    "series": Series,
    "franchises": Franchise,
}


class Edition(TypedDict):
    name: str
    uses: int


def _uses(kind: TermKind) -> Expression:
    """What "uses" counts: games for genres and series; for a company the games it
    developed (or worked on a release of) plus the releases it published."""
    if kind == "companies":
        return (
            Count("developed", distinct=True)
            + Count("developed_releases", distinct=True)
            + Count("published", distinct=True)
        )
    return Count("works", distinct=True)


def _rank(field: str, query: str) -> Case:
    """0 for names starting with the query, else 1."""
    if not query:
        return Case(default=Value(0), output_field=IntegerField())
    return Case(
        When(**{f"{field}__istartswith": query}, then=Value(0)),
        default=Value(1),
        output_field=IntegerField(),
    )


def named(kind: TermKind, query: str) -> Q:
    """Whose name contains the query – a genre's in any language or spelling."""
    if kind == "genres":
        return Q(pk__in=genres_named(query))
    return Q(name__icontains=query)


def genres_named(query: str) -> list[object]:
    wanted = query.casefold()
    return [
        genre.pk
        for genre in Genre.objects.order_by("pk")
        if any(wanted in spelling.casefold() for spelling in genre.spellings)
    ]


def search_terms(kind: TermKind, query: str = "", limit: int = 20) -> QuerySet[Term]:
    query = query.strip()
    qs = MODELS[kind].objects.all()
    if query:
        qs = qs.filter(named(kind, query))
    qs = qs.annotate(uses=_uses(kind), rank=_rank("name", query))
    return qs.order_by("rank", "-uses", "name")[:limit]


def editions(query: str = "", limit: int = 20) -> list[Edition]:
    query = query.strip()
    qs = Release.objects.exclude(edition="")
    if query:
        qs = qs.filter(edition__icontains=query)
    rows = (
        qs.order_by()
        .values("edition")
        .annotate(uses=Count("id"), rank=_rank("edition", query))
        .order_by("rank", "-uses", "edition")[:limit]
    )
    return [{"name": row["edition"], "uses": row["uses"]} for row in rows]


class TermWork(TypedDict):
    id: object
    item_id: object | None
    title: str
    year: int | None
    cover_url: str | None
    cover_aspect: float | None
    cover_from_game: bool
    manufacturer: str
    platforms: list[Platform]


class GameEntry(TermWork):
    sort_title: str
    genres: list[str]
    series: list[str]
    developers: list[str]


class RelatedTerm(TypedDict):
    kind: TermKind
    id: object
    name: str
    count: int


class TermRefOut(TypedDict):
    id: object
    name: str


class CompanyDetails(TypedDict):
    founded: int | None
    dissolved: int | None
    country: str
    headquarters: str
    website: str
    parent: TermRefOut | None
    subsidiaries: list[TermRefOut]


def company_details(company: Company) -> CompanyDetails:
    parent = company.parent
    return {
        "founded": company.founded,
        "dissolved": company.dissolved,
        "country": company.country,
        "headquarters": company.headquarters,
        "website": company.website,
        "parent": {"id": parent.pk, "name": parent.name} if parent else None,
        "subsidiaries": [
            {"id": c.pk, "name": c.name} for c in company.subsidiaries.order_by("name")
        ],
    }


class GenreNames(TypedDict):
    name: str
    names: dict[str, str]
    aliases: list[str]


class TermDetail(TypedDict):
    id: object
    name: str
    description: str
    description_language: str
    descriptions: dict[str, str]
    image_url: str | None
    image_tone: str
    works: list[TermWork]
    published: list[TermWork]
    related: list[RelatedTerm]
    company: CompanyDetails | None
    genre: GenreNames | None
    franchise: TermRefOut | None
    parts: list[TermRefOut]


def _games(works: QuerySet[Work]) -> list[Work]:
    found = works.distinct().prefetch_related(
        "releases__platform__manufacturer", "genres", "series", "franchises", "developers"
    )
    return sorted(found.order_by("title", "pk"), key=lambda work: work.first_sort_date)


def _work(work: Work, platform: Platform | None = None) -> TermWork:
    """A game as a card: with a platform as its release there looks – never with another
    platform's box – and that platform named first."""
    releases = sorted(work.releases.all(), key=lambda r: (r.sort_date, r.pk))
    here = [r for r in releases if platform and r.platform_id == platform.pk]
    covered = next((r for r in here or releases if r.cover), None)
    shown = covered or here[0] if here else None
    cover = (shown.cover_url, shown.cover_aspect) if shown else work.shown_cover()
    years = [r.year for r in releases if r.year]
    platforms = {r.platform.pk: r.platform for r in releases}
    return {
        "id": work.pk,
        "item_id": None,
        "title": work.title,
        "year": work.first_release_date.year
        if work.first_release_date
        else min(years, default=None),
        "cover_url": cover[0],
        "cover_aspect": cover[1],
        "cover_from_game": bool(shown and not shown.cover and work.cover),
        "manufacturer": (shown or covered or releases[0]).platform.maker if releases else "",
        "platforms": sorted(
            platforms.values(), key=lambda p: (p != platform, p.release_year or 0, p.name)
        ),
    }


def catalog_games() -> list[GameEntry]:
    """Every game of the catalog, as the overview lists it."""
    return [
        {
            **_work(work),
            "sort_title": work.sort_title,
            "genres": sorted(g.label for g in work.genres.all()),
            "series": sorted(s.name for s in work.series.all()),
            "developers": sorted(c.name for c in work.developers.all()),
        }
        for work in _games(Work.objects.all())
    ]


def related_terms(
    term: Term | Platform, works: Iterable[Work], limit: int = 12
) -> list[RelatedTerm]:
    """The genres, series and developers these games have most often (besides `term`). A
    game given several times – once per copy – counts as often."""
    counts: Counter[tuple[TermKind, object]] = Counter()
    names: dict[tuple[TermKind, object], str] = {}
    for work in works:
        for kind, terms in (
            ("genres", work.genres.all()),
            ("series", work.series.all()),
            ("franchises", work.franchises.all()),
            ("companies", work.developers.all()),
        ):
            for other in terms:
                if type(other) is type(term) and other.pk == term.pk:
                    continue
                key = (cast(TermKind, kind), other.pk)
                counts[key] += 1
                names[key] = other.label
    top = sorted(counts.items(), key=lambda entry: (-entry[1], names[entry[0]].lower()))
    return [
        {"kind": kind, "id": pk, "name": names[(kind, pk)], "count": count}
        for (kind, pk), count in top[:limit]
    ]


def term_detail(term: Term) -> TermDetail:
    """A term with its games, oldest first: a company's developed ones in `works` and
    those it published (a release of) in `published`; genres and series only have
    `works`. `related`: what these games have in common besides it."""
    published: list[Work] = []
    if isinstance(term, Company):
        # The games it developed, or worked on one release of.
        works = _games(Work.objects.filter(Q(developers=term) | Q(releases__developers=term)))
        published = _games(Work.objects.filter(releases__publisher=term))
    elif isinstance(term, Genre):
        works = _games(Work.objects.filter(genres=term))
    elif isinstance(term, Franchise):
        works = _games(Work.objects.filter(franchises=term))
    else:
        works = _games(Work.objects.filter(series=term))
    every = list({w.pk: w for w in [*works, *published]}.values())
    return term_page(
        term,
        works=[_work(w) for w in works],
        published=[_work(w) for w in published],
        related=related_terms(term, every),
    )


def term_page(
    term: Term, *, works: list[TermWork], published: list[TermWork], related: list[RelatedTerm]
) -> TermDetail:
    """What is known of a term, with these entries: the catalog's games or a library's
    copies (collection.selectors.terms)."""
    description, language = description_for(term.descriptions)
    return {
        "id": term.pk,
        "name": term.label,
        "description": description,
        "description_language": language,
        "descriptions": term.descriptions,
        "image_url": term.image.url if term.image else None,
        "image_tone": term.image_tone,
        "works": works,
        "published": published,
        "related": related,
        "company": company_details(term) if isinstance(term, Company) else None,
        "genre": {"name": term.name, "names": term.names, "aliases": term.aliases}
        if isinstance(term, Genre)
        else None,
        "franchise": (
            {"id": term.franchise.pk, "name": term.franchise.name}
            if isinstance(term, Series) and term.franchise
            else None
        ),
        "parts": (
            [{"id": s.pk, "name": s.name} for s in term.series.order_by("name")]
            if isinstance(term, Franchise)
            else []
        ),
    }


class PlatformGames(TypedDict):
    works: list[TermWork]
    related: list[RelatedTerm]


def platform_games(platform: Platform) -> PlatformGames:
    """The catalog's games with a release on the platform, oldest first, and what they
    have in common (genres, series, developers)."""
    works = _games(Work.objects.filter(releases__platform=platform))
    return {"works": [_work(w, platform) for w in works], "related": related_terms(platform, works)}
