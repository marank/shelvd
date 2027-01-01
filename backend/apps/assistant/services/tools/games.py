"""Finding games of a library, and one game in detail."""

from __future__ import annotations

import random
import re
import unicodedata
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from decimal import Decimal
from math import log
from typing import Any
from uuid import UUID

from django.utils.timezone import localdate

from apps.accounts.models import User
from apps.catalog.vocabulary import GAME_MODES, LANGUAGES, PERSPECTIVES, name_of
from apps.collection.models import Item, ItemStatus, Library
from apps.collection.selectors.conditions import (
    fact_value,
    field_value,
    first_release,
    play_time,
)
from apps.collection.selectors.grouping import played
from apps.collection.selectors.items import base_queryset, list_items, mark_played
from apps.play.selectors.states import states_of

from ...schemas import (
    CheckTitlesInput,
    GameFilters,
    GetGameInput,
    SearchGamesInput,
)
from .base import Context, ToolError, find_library, labels, matches, number


def _most(one: int | None, other: int | None) -> int | None:
    return max((n for n in (one, other) if n is not None), default=None)


@dataclass
class Game:
    """One game of a library, from its copies."""

    item: Item  # one of its copies: the game's own values are the same on all
    platforms: dict[str, str] = dataclass_field(default_factory=dict)  # name → status there
    short_names: set[str] = dataclass_field(default_factory=set)
    owned_on: set[str] = dataclass_field(default_factory=set)
    titles: set[str] = dataclass_field(default_factory=set)  # the game's and its copies'
    copies: list[Item] = dataclass_field(default_factory=list)
    publishers: set[str] = dataclass_field(default_factory=set)  # of its copies' releases
    added: Any = None
    players_offline: int | None = None  # the most any of its copies allows
    players_online: int | None = None

    def add(self, item: Item) -> None:
        platform = item.release.platform
        self.copies.append(item)
        self.platforms[platform.name] = played(item).status
        self.short_names.add(platform.short_name)
        if item.status == ItemStatus.OWNED:
            self.owned_on.add(platform.name)
        self.added = max(self.added or item.created_at, item.created_at)
        shown = item.shown
        self.titles |= {item.release.work.title, shown.title}
        if shown.publisher:
            self.publishers.add(shown.publisher.name)
        self.players_offline = _most(self.players_offline, shown.players_offline)
        self.players_online = _most(self.players_online, shown.players_online)

    @property
    def owned(self) -> bool:
        return bool(self.owned_on)

    @property
    def hours(self) -> Decimal | None:
        return play_time(self.item, "game.time_main")

    @property
    def score(self) -> Decimal | None:
        return field_value(self.item, "game.critic_score")

    @property
    def year(self) -> int | None:
        day = self.item.release.work.first_release_date
        return day.year if day else None

    def out(self) -> dict[str, Any]:
        work = self.item.release.work
        return {
            "id": str(work.pk),
            "title": work.title,
            "platforms": sorted(self.platforms),
            "genres": labels(self.item, "game.genres"),
            "series": labels(self.item, "game.series"),
            # Of the copies on the shelf (the company on the box).
            "publishers": sorted(self.publishers),
            "first_released": self.year,
            "hours_main_story": number(self.hours),
            "hours_completionist": number(play_time(self.item, "game.time_complete")),
            "critic_score": number(self.score),
            "play_status": played(self.item).anywhere,
            # The person's own, 1–10; null: not rated.
            "my_rating": played(self.item).rating,
            # Only where it says more than the game's status: several platforms.
            "play_status_by_platform": self.platforms if len(self.platforms) > 1 else None,
        }


SEARCH_READS = [
    "game.genres", "game.series", "game.franchises", "game.modes", "game.time_main",
    "play.anywhere", "play.rating",
]  # fmt: skip
SORTS: dict[str, tuple[Callable[[Game], Any], bool]] = {
    "shortest": (lambda g: g.hours, False),
    "longest": (lambda g: g.hours, True),
    "best_rated": (lambda g: g.score, True),
    "my_favourites": (lambda g: played(g.item).rating, True),
    "newest": (lambda g: first_release(g.item), True),
    "oldest": (lambda g: first_release(g.item), False),
    "recently_added": (lambda g: g.added, True),
}


def games_of(
    library: Library, user: User, query: str = "", reads: Iterable[str] = ()
) -> list[Game]:
    """The library's games in title order, each with its platforms. `reads`: fields looked
    at beyond what a `Game` says of itself."""
    games: dict[UUID, Game] = {}
    # A query must not find out who has a game, where it is or what is noted about it.
    for item in list_items(
        library, query=query, user=user, reads=[*SEARCH_READS, *reads], search_private=False
    ):
        games.setdefault(item.release.work_id, Game(item)).add(item)
    return list(games.values())


def _in_range(value: float | int | None, low: float | None, high: float | None) -> bool:
    if value is None:
        return False
    return (low is None or value >= low) and (high is None or value <= high)


def _named_so(game: Game, q: GameFilters) -> bool:
    """Whether the game carries the names wished for (genres, platforms …)."""
    item = game.item
    return (
        matches(q.genres, labels(item, "game.genres"))
        and matches(q.platforms, [*game.platforms, *game.short_names])
        and matches(q.publishers, game.publishers)
        and matches(q.series, [*labels(item, "game.series"), *labels(item, "game.franchises")])
        and matches(q.modes, labels(item, "game.modes"))
        and matches(q.perspectives, labels(item, "game.perspectives"))
        and matches(q.languages, labels(item, "game.languages"))
        and (not q.developers or matches(q.developers, labels(item, "game.developers")))
    )


def _measures_up(game: Game, q: GameFilters) -> bool:
    """Whether the game's figures lie in the ranges wished for; one not known doesn't."""
    ranges: list[tuple[float | int | None, float | None, float | None]] = [
        (number(game.score), q.min_score, None),
        (played(game.item).rating, q.min_my_rating, None),
        (game.year, q.released_from, q.released_until),
        (game.players_offline, q.min_players_offline, None),
        (game.players_online, q.min_players_online, None),
    ]
    if game.hours is not None or not q.include_unknown_length:
        ranges.append((number(game.hours), q.min_hours, q.max_hours))
    return all(
        _in_range(value, low, high)
        for value, low, high in ranges
        if low is not None or high is not None
    )


COPY_FILTERS = (
    "regions", "editions", "formats", "conditions", "completeness", "age_ratings",
    "added_from", "added_until",
)  # fmt: skip


def _asks_of_copies(q: GameFilters) -> bool:
    return any(getattr(q, name) is not None for name in COPY_FILTERS)


def _copy_fits(item: Item, q: GameFilters) -> bool:
    """Whether this copy is the one asked for: all of it, not one copy's region and
    another's condition. What isn't recorded for it doesn't fit."""
    shown, added = item.shown, localdate(item.created_at)
    return (
        (q.include_sold or item.status == ItemStatus.OWNED)
        and (not q.regions or shown.region in q.regions)
        and matches(q.editions, [shown.edition])
        and (not q.formats or item.format in q.formats)
        and (not q.conditions or item.condition in q.conditions)
        and (not q.completeness or item.completeness in q.completeness)
        and matches(q.age_ratings, [shown.age_rating])
        and (q.added_from is None or added >= q.added_from)
        and (q.added_until is None or added <= q.added_until)
    )


def fitting(game: Game, q: GameFilters) -> list[Item]:
    """The game's copies that are asked for, where the question is about copies."""
    return [item for item in game.copies if _copy_fits(item, q)]


def _wanted(game: Game, q: GameFilters) -> bool:
    return (
        (q.include_sold or game.owned)
        and (not _asks_of_copies(q) or bool(fitting(game, q)))
        and (not q.play_status or played(game.item).anywhere in q.play_status)
        and _named_so(game, q)
        and _measures_up(game, q)
    )


def _sorted(games: list[Game], sort: str | None) -> list[Game]:
    """By the wished order, games without that value last; titles break ties."""
    if sort == "random":
        return random.sample(games, len(games))
    if sort not in SORTS:
        return games
    key, descending = SORTS[sort]
    known = [game for game in games if key(game) is not None]
    known.sort(key=key, reverse=descending)
    return known + [game for game in games if key(game) is None]


def find_games(
    library: Library, user: User, q: GameFilters, reads: Iterable[str] = ()
) -> list[Game]:
    reads = [*reads, *(["game.developers"] if q.developers else [])]
    return [game for game in games_of(library, user, q.query or "", reads) if _wanted(game, q)]


# What two games can share, and how much it says: the same line of games most, a genre
# less. What few games of the shelf have counts more than what half of them do.
TRAITS = {
    "series": ("game.series", 5),
    "franchises": ("game.franchises", 3),
    "developers": ("game.developers", 3),
    "genres": ("game.genres", 2),
    "perspectives": ("game.perspectives", 1),
}
TRAIT_READS = [field for field, _weight in TRAITS.values()]
Shared = dict[str, list[str]]


def _like(library: Library, user: User, game_id: UUID) -> tuple[Game, list[Game]]:
    """The game others are compared with, and the whole shelf: what is rare on it counts."""
    shelf = games_of(library, user, reads=TRAIT_READS)
    like = next((game for game in shelf if game.item.release.work_id == game_id), None)
    if like is None:
        raise ToolError(f'No game with the id "{game_id}" in "{library.name}".')
    return like, shelf


def _alike(like: Game, shelf: list[Game], games: list[Game]) -> list[tuple[Game, Shared]]:
    """Those of `games` that are like `like`, the closest first, each with what it shares."""
    wanted = {trait: set(labels(like.item, field)) for trait, (field, _w) in TRAITS.items()}
    common = {
        trait: Counter(name for game in shelf for name in labels(game.item, field))
        for trait, (field, _w) in TRAITS.items()
    }
    found: list[tuple[float, Game, Shared]] = []
    for game in games:
        if game.item.release.work_id == like.item.release.work_id:
            continue
        shared = {
            trait: sorted(wanted[trait].intersection(labels(game.item, field)))
            for trait, (field, _w) in TRAITS.items()
        }
        # The same point of view alone makes no two games alike.
        if any(names for trait, names in shared.items() if trait != "perspectives"):
            weight = sum(
                TRAITS[trait][1] * (1 + log(len(shelf) / common[trait][name]))
                for trait, names in shared.items()
                for name in names
            )
            found.append((weight, game, {t: names for t, names in shared.items() if names}))
    # Among equals the better rated first; titles break ties.
    found.sort(key=lambda entry: (round(entry[0], 6), entry[1].score or 0), reverse=True)
    return [(game, shared) for _weight, game, shared in found]


def _told(game: Game, q: GameFilters) -> dict[str, Any]:
    """The game as a search tells it; asked about copies, with those that fit."""
    if not _asks_of_copies(q):
        return game.out()
    return {**game.out(), "matching_copies": [_copy(item) for item in fitting(game, q)]}


def search_games(ctx: Context, q: SearchGamesInput) -> dict[str, Any]:
    library = find_library(ctx, q.library)
    if q.similar_to is None:
        found = find_games(library, ctx.user, q)
        page = _sorted(found, q.sort)[q.offset : q.offset + q.limit]
        return {"library": library.name, "total": len(found), "games": [_told(g, q) for g in page]}
    like, shelf = _like(library, ctx.user, q.similar_to)
    alike = _alike(like, shelf, find_games(library, ctx.user, q, TRAIT_READS))
    shares = {id(game): shared for game, shared in alike}
    ordered = _sorted([game for game, _shared in alike], q.sort)
    return {
        "library": library.name,
        "similar_to": like.item.release.work.title,
        "total": len(ordered),
        "games": [
            {**game.out(), "shared": shares[id(game)]}
            for game in ordered[q.offset : q.offset + q.limit]
        ],
    }


_ARTICLE = re.compile(r"^(?:the|a|an|der|die|das) ")
_BRACKETS = re.compile(r"[(\[][^)\]]*[)\]]")
MAX_SIMILAR = 5


def _words(title: str) -> str:
    """A title as it is compared: no case, accents, punctuation or leading article. "+"
    is a word of its own – "N++" would be nothing but "n" without it."""
    spelled = title.replace("&", " and ").replace("+", " plus ")
    plain = unicodedata.normalize("NFKD", spelled).casefold()
    plain = "".join(char for char in plain if not unicodedata.combining(char))
    spaced = " ".join(re.sub(r"[^\w\s]", "", re.sub(r"[-–—:/_]", " ", plain)).split())
    return _ARTICLE.sub("", spaced)


def _keys(asked: str) -> list[str]:
    """How an asked title may be found: as it is, and without what stands in brackets –
    lists add "(Complete Edition)" or an abbreviation there."""
    keys = [_words(asked), _words(_BRACKETS.sub(" ", asked))]
    return [key for key in dict.fromkeys(keys) if key]


def _within(short: str, long: str) -> bool:
    """`short` as whole words inside `long`: "Grime" in "Grime Definitive Edition"."""
    return len(short) >= 3 and short != long and f" {short} " in f" {long} "


@dataclass(frozen=True)
class Hit:
    """A game of the library with those of its copies a check counts."""

    game: Game
    copies: list[Item]

    def out(self) -> dict[str, Any]:
        work = self.game.item.release.work
        return {
            "id": str(work.pk),
            "title": work.title,
            "platforms": sorted({item.release.platform.name for item in self.copies}),
            "play_status": played(self.game.item).anywhere,
            # Which edition it is: the same game comes from several publishers.
            "copies": [
                {
                    "platform": item.release.platform.name,
                    "publisher": item.shown.publisher.name if item.shown.publisher else None,
                    "edition": item.shown.edition or None,
                }
                for item in self.copies
            ],
        }


def _counted(game: Game, q: CheckTitlesInput) -> list[Item]:
    """The game's owned copies on the platforms and from the publishers asked for."""
    return [
        item
        for item in game.copies
        if item.status == ItemStatus.OWNED
        and matches(q.platforms, [item.release.platform.name, item.release.platform.short_name])
        and matches(q.publishers, [item.shown.publisher.name] if item.shown.publisher else [])
    ]


def check_titles(ctx: Context, q: CheckTitlesInput) -> dict[str, Any]:
    """A list of titles against the library, in one go: which the person owns."""
    library = find_library(ctx, q.library)
    named: dict[str, list[Hit]] = {}
    for game in games_of(library, ctx.user):
        copies = _counted(game, q)
        if copies:
            for key in {_words(title) for title in game.titles}:
                named.setdefault(key, []).append(Hit(game, copies))
    rows = []
    for asked in q.titles:
        keys = _keys(asked)
        exact = next((named[key] for key in keys if key in named), [])
        row: dict[str, Any] = {"asked": asked, "in_collection": bool(exact)}
        if exact:
            row["matches"] = [hit.out() for hit in exact]
        elif keys:
            # Not the same title, but one holds the other: a subtitle, an edition.
            close = {
                hit.game.item.release.work_id: hit
                for other, hits in named.items()
                if any(_within(key, other) or _within(other, key) for key in keys)
                for hit in hits
            }
            if close:
                row["similar"] = [hit.out() for hit in list(close.values())[:MAX_SIMILAR]]
        rows.append(row)
    return {
        "library": library.name,
        "asked": len(rows),
        "in_collection": sum(row["in_collection"] for row in rows),
        "titles": rows,
    }


def _copy(item: Item) -> dict[str, Any]:
    release = item.shown
    return {
        "copy_id": str(item.pk),
        "platform": release.platform.name,
        "edition": release.edition or None,
        "region": release.region,
        "format": item.format,
        "status": item.status,
        "completeness": item.completeness or None,
        "condition": item.condition or None,
        "age_rating": release.age_rating or None,
        "publisher": release.publisher.name if release.publisher else None,
        "released": release.release_date.isoformat() if release.release_date else None,
        "players_offline": release.players_offline,
        "players_online": release.players_online,
        "added": localdate(item.created_at).isoformat(),
    }


def get_game(ctx: Context, q: GetGameInput) -> dict[str, Any]:
    library = find_library(ctx, q.library)
    items = list(base_queryset(library).filter(release__work_id=q.game_id))
    if not items:
        raise ToolError(f'No game with the id "{q.game_id}" in "{library.name}".')
    mark_played(ctx.user, items)
    game = Game(items[0])
    for item in items:
        game.add(item)
    work = items[0].release.work
    facts = {fact.source: fact for fact in work.facts.all()}
    return {
        **game.out(),
        "library": library.name,
        "summary": work.summary or None,
        "summary_languages": sorted(work.summaries),
        "franchises": labels(items[0], "game.franchises"),
        "developers": labels(items[0], "game.developers"),
        "modes": [name_of(GAME_MODES, mode) for mode in work.game_modes],
        "perspectives": [name_of(PERSPECTIVES, one) for one in work.perspectives],
        "languages": sorted(name_of(LANGUAGES, code) for code in work.languages),
        "hours_main_plus_extras": number(play_time(items[0], "game.time_extra")),
        "critics_recommending_percent": number(fact_value(items[0], "opencritic", "recommended")),
        "more_at": [fact.url for fact in facts.values() if fact.url],
        "copies": [_copy(item) for item in items],
        "play": [
            {
                "platform": state.platform.name,
                "status": state.status,
                "completed_100_percent": state.completed,
                "finished_on": state.finished_on.isoformat() if state.finished_on else None,
            }
            for state in states_of(ctx.user, [work.pk])
        ],
    }
