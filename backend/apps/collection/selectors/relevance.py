"""How well a copy answers a search: what is in the title comes first, what only fits by
its series, franchise, genre … last. The search itself (`items.search_q`) finds them all."""

from __future__ import annotations

import re
import unicodedata

from ..models import Item

# What `sort` says for "best match first".
RELEVANCE = "relevance"


def _plain(text: str) -> str:
    """Lower case, no accents, words parted by one blank: "Pokémon: X" → "pokemon x"."""
    bare = unicodedata.normalize("NFKD", text.casefold())
    bare = "".join(c for c in bare if not unicodedata.combining(c))
    return " ".join(re.findall(r"[^\W_]+", re.sub("['\u2019]", "", bare)))


def _distance(word: str, titles: str, details: str) -> int:
    """How far from the title a word is found: begins a word of it, is within one, is in
    the box's own details, or somewhere else."""
    if f" {word}" in titles:
        return 0
    if word in titles:
        return 1
    return 2 if f" {word}" in details else 3


def by_relevance(items: list[Item], query: str) -> list[Item]:
    """Best match first; equally good ones keep their order."""
    asked = _plain(query)

    def rank(item: Item) -> tuple[int, int]:
        release = item.shown
        title = _plain(item.display_title)
        titles = f" {title} {_plain(release.work.title)}"
        platform = release.platform
        details = " " + _plain(f"{platform.name} {platform.short_name} {release.edition}")
        far = sum(_distance(word, titles, details) for word in asked.split())
        if title == asked:
            return far, 0
        return far, 1 if f"{title} ".startswith(f"{asked} ") else 2

    return sorted(items, key=rank)
