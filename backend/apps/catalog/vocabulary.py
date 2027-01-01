"""Fixed values of a game: how it's played, its languages – and the genres everybody knows
under several names. Stored are the keys, so a value reads the same whatever source it came
from; a value no list has is kept as the source wrote it.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import NamedTuple

# Key → English name (IGDB's). The frontend has the names in the reader's language.
GAME_MODES = {
    "single_player": "Single player",
    "multiplayer": "Multiplayer",
    "coop": "Co-operative",
    "split_screen": "Split screen",
    "mmo": "Massively Multiplayer Online (MMO)",
    "battle_royale": "Battle Royale",
}
PERSPECTIVES = {
    "first_person": "First person",
    "third_person": "Third person",
    "isometric": "Bird view / Isometric",
    "side_view": "Side view",
    "text": "Text",
    "auditory": "Auditory",
    "vr": "Virtual Reality",
}
LANGUAGES = {
    "ar": "Arabic",
    "zh-Hans": "Chinese (Simplified)",
    "zh-Hant": "Chinese (Traditional)",
    "cs": "Czech",
    "da": "Danish",
    "nl": "Dutch",
    "en": "English",
    "en-GB": "English (UK)",
    "fi": "Finnish",
    "fr": "French",
    "de": "German",
    "el": "Greek",
    "he": "Hebrew",
    "hu": "Hungarian",
    "it": "Italian",
    "ja": "Japanese",
    "ko": "Korean",
    "no": "Norwegian",
    "pl": "Polish",
    "pt-BR": "Portuguese (Brazil)",
    "pt-PT": "Portuguese (Portugal)",
    "ru": "Russian",
    "es-MX": "Spanish (Mexico)",
    "es-ES": "Spanish (Spain)",
    "sv": "Swedish",
    "th": "Thai",
    "tr": "Turkish",
    "uk": "Ukrainian",
    "vi": "Vietnamese",
}


def key_of(known: dict[str, str], value: str) -> str:
    """The key of a name or key in any case; an unknown value as it is, spaces tidied."""
    value = " ".join(value.split())
    wanted = value.casefold()
    return next(
        (k for k, name in known.items() if wanted in (k.casefold(), name.casefold())), value
    )


def keys_of(known: dict[str, str], values: Iterable[str]) -> list[str]:
    """Each once, in the order given, without blanks."""
    return list(dict.fromkeys(key for value in values if (key := key_of(known, value))))


def language_keys[K](languages: dict[str, list[K]]) -> dict[str, list[K]]:
    """Languages by key, each with what it covers once; those that cover nothing left out."""
    found: dict[str, list[K]] = {}
    for name, kinds in languages.items():
        if kinds and (key := key_of(LANGUAGES, name)):
            found[key] = list(dict.fromkeys([*found.get(key, []), *kinds]))
    return found


def name_of(known: dict[str, str], key: str) -> str:
    return known.get(key, key)


class KnownGenre(NamedTuple):
    """A genre as sources and people write it. Only names that mean the same."""

    en: str
    de: str
    aliases: tuple[str, ...] = ()

    @property
    def spellings(self) -> set[str]:
        return {name.casefold() for name in (self.en, self.de, *self.aliases)}


GENRES = (
    KnownGenre("Adventure", "Adventure", ("Abenteuer",)),
    KnownGenre("Role-playing game", "Rollenspiel", ("RPG", "Role-playing (RPG)", "Role-playing")),
    KnownGenre("Platformer", "Jump 'n' Run", ("Platform", "Jump'n'Run", "Jump and Run")),
    KnownGenre("Strategy", "Strategie"),
    KnownGenre("Real-time strategy", "Echtzeitstrategie", (
        "Real Time Strategy", "Real Time Strategy (RTS)", "RTS",
    )),
    KnownGenre("Turn-based strategy", "Rundenstrategie", ("Turn-based strategy (TBS)", "TBS")),
    KnownGenre("Simulation", "Simulation", ("Simulator",)),
    KnownGenre("Racing", "Rennspiel"),
    KnownGenre("Fighting", "Kampfspiel"),
    KnownGenre("Sports", "Sport"),
    KnownGenre("Shoot 'em up", "Shoot 'em up", ("Shoot'em Up", "Shmup")),
    KnownGenre("Beat 'em up", "Beat 'em up", ("Beat'em Up",)),
    KnownGenre("Hack and slash", "Hack and Slash", ("Hack & Slash",)),
    KnownGenre("Point-and-click", "Point-and-Click", (
        "Point-and-click adventure", "Point and click",
    )),
    KnownGenre("Card & Board Game", "Karten- und Brettspiel"),
    KnownGenre("Music", "Musik"),
    KnownGenre("Pinball", "Flipper"),
    KnownGenre("Quiz", "Quiz", ("Quiz/Trivia", "Trivia")),
    KnownGenre("Tactical", "Taktik"),
    KnownGenre("First-person shooter", "Ego-Shooter", ("FPS", "First Person Shooter")),
)  # fmt: skip


def known_genre(name: str) -> KnownGenre | None:
    wanted = " ".join(name.split()).casefold()
    return next((genre for genre in GENRES if wanted in genre.spellings), None)
