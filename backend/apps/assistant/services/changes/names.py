"""Finding what a person means by a name: "superraregames" is "Super Rare Games", "robin"
is Robin Müller if there is only one. What can't be told for sure is a `UnclearError`, whose
words tell the model what to ask – never whose names are there: people and places are not
given out."""

from __future__ import annotations

import unicodedata
from collections.abc import Iterable
from decimal import Decimal
from difflib import get_close_matches
from typing import Any

from django.db.models import Model

from apps.accounts.models import User
from apps.catalog.models import Company, Franchise, Genre, Platform, Series, Work
from apps.catalog.vocabulary import GAME_MODES, PERSPECTIVES, name_of
from apps.collection.models import Library, Location, Person, Tag

from .fields import FIELDS, Value, Values, linked, plain, read_period

KINDS: dict[type[Model], str] = {
    Company: "company", Genre: "genre", Series: "series", Franchise: "franchise"
}  # fmt: skip


class UnclearError(Exception):
    """Something only the person can answer, or the model has to put differently."""


def key(name: str) -> str:
    """A name without case, accents, spaces and punctuation."""
    flat = unicodedata.normalize("NFKD", name.casefold())
    return "".join(char for char in flat if char.isalnum())


def _spellings(term: Any) -> list[str]:
    return term.spellings if isinstance(term, Genre) else [term.name]


def _words(name: str) -> set[str]:
    return {key(word) for word in name.split()} - {""}


class Names:
    """Names as one person means them in one library. `new`: names the person agreed to
    have added; anything else that isn't there is asked about."""

    def __init__(self, user: User, library: Library, new: Iterable[str]) -> None:
        self.user, self.library = user, library
        self.new = {key(name) for name in new}
        self._known: dict[type[Model], list[Any]] = {}
        self._plain: dict[str, dict[str, str]] = {}

    def values(self, field: str, given: Any) -> Values:
        """What the tool was given for `field`, as values; raises `UnclearError`."""
        names = [str(name).strip() for name in (given if isinstance(given, list) else [given])]
        found = [self._value(field, name) for name in names if name]
        if not found and not isinstance(given, list):
            raise UnclearError(f'{field}: empty. To remove a value, name the field in "clear".')
        return list({value["id"] or value["name"]: value for value in found}.values())

    def _value(self, field: str, name: str) -> Value:
        model = FIELDS[field].refers_to
        if model is Person:
            return self._person(name)
        if model is Location:
            return self._place(name)
        if model is Platform:
            return self._platform(name)
        if model is not None:
            return self._term(model, name)
        if field in ("modes", "perspectives", "tags"):
            return self._word(field, name)
        if field in ("release_date", "first_release_date"):
            try:
                read_period(name)
            except ValueError as exc:
                raise UnclearError(
                    f'{field}: "{name}" is not a date; write 2017-04-28, 2017-04, '
                    "2017-Q2, 2017-H1, 2017 or tba."
                ) from exc
            name = name.lower() if name.lower() == "tba" else name.upper()
        if field in ("purchase_price", "current_value"):
            name = f"{Decimal(name):.2f}"  # as it is stored
        return plain(name)[0]

    def _all(self, model: type[Model]) -> list[Any]:
        if model not in self._known:
            entries: Any = model._default_manager.order_by("pk")
            if model is Location:
                entries = entries.select_related("parent")
            if model in (Person, Location):
                entries = entries.filter(library=self.library)
            self._known[model] = list(entries)
        return self._known[model]

    def _term(self, model: type[Model], name: str) -> Value:
        name = " ".join(name.split())
        known = self._all(model)
        hits = [term for term in known if term.name.casefold() == name.casefold()] or [
            term for term in known if key(name) in {key(one) for one in _spellings(term)}
        ]
        kind = KINDS[model]
        if len(hits) == 1:
            return linked(hits[0])[0]
        if hits:
            raise UnclearError(f'Several {kind} entries fit "{name}": {_quoted(hits)}. Ask which.')
        if key(name) in self.new:
            return {"id": None, "name": name}
        close = _similar(name, [term.label for term in known])
        hint = f" Similar ones: {close}." if close else ""
        raise UnclearError(
            f'There is no {kind} "{name}" yet.{hint} Ask the person which one they mean or '
            "whether to add it; to add it, repeat the call with the name in new_names."
        )

    def _platform(self, name: str) -> Value:
        known = self._all(Platform)
        hits = [p for p in known if key(name) in (key(p.name), key(p.short_name))]
        if len(hits) == 1:
            return linked(hits[0])[0]
        close = _similar(name, [p.name for p in known])
        hint = f" Similar ones: {close}." if close else ""
        raise UnclearError(f'No platform is called "{name}".{hint} New ones can\'t be added here.')

    def _person(self, name: str) -> Value:
        people = self._all(Person)
        if key(name) == "me":
            mine = [person for person in people if person.user_id == self.user.pk]
            if len(mine) == 1:
                return linked(mine[0])[0]
            raise UnclearError("It isn't recorded which person here is the user: ask for the name.")
        return self._private(name, people, "person", lambda person: person.name)

    def _place(self, name: str) -> Value:
        return self._private(name, self._all(Location), "place", lambda place: place.path)

    def _private(self, name: str, known: list[Any], kind: str, full: Any) -> Value:
        """A person or place by its whole name, else by some of its words, if only one fits."""
        hits = (
            [entry for entry in known if key(full(entry)) == key(name)]
            or [entry for entry in known if key(entry.name) == key(name)]
            or [entry for entry in known if _words(name) and _words(name) <= _words(full(entry))]
        )
        if len(hits) == 1:
            return linked(hits[0])[0]
        if hits:
            more = "the full name" if kind == "person" else "the place it is in, too"
            raise UnclearError(f'More than one {kind} here fits "{name}": ask for {more}.')
        if key(name) in self.new:
            return {"id": None, "name": " ".join(name.split())[:200]}
        raise UnclearError(
            f'No {kind} here is called "{name}". Ask the person whether to add "{name}" or '
            "whether it is called something else; to add it, repeat the call with the name "
            "in new_names."
        )

    def _word(self, field: str, name: str) -> Value:
        """Modes, perspectives (by name or key) and tags (spelled as they already are)."""
        vocabulary = {"modes": GAME_MODES, "perspectives": PERSPECTIVES}.get(field, {})
        if field not in self._plain:
            words: Iterable[str]
            if field == "tags":
                words = Tag.objects.filter(library=self.library).values_list("name", flat=True)
            else:
                column = "game_modes" if field == "modes" else field
                lists = Work.objects.exclude(**{column: []}).values_list(column, flat=True)
                words = {*vocabulary, *(word for one in lists for word in one)}
            self._plain[field] = {
                spelling: word
                for word in sorted(words)
                for spelling in (key(word), key(name_of(vocabulary, word)))
            }
        known = self._plain[field]
        if key(name) in known:
            return plain(known[key(name)])[0]
        if field == "tags" or key(name) in self.new:
            return plain(name[:100])[0]
        names = dict.fromkeys(name_of(vocabulary, word) for word in known.values())
        raise UnclearError(
            f'{field}: "{name}" is not used yet; there are {", ".join(names) or "none"}. '
            "Use one of these, or ask the person and repeat the call with it in new_names."
        )


def _quoted(entries: Iterable[Any]) -> str:
    return ", ".join(f'"{entry.name}"' for entry in entries)


def _similar(name: str, known: list[str]) -> str:
    wanted = key(name)
    by_key = {key(one): one for one in known}
    parts = [k for k in by_key if len(wanted) > 2 and (wanted in k or (len(k) > 3 and k in wanted))]
    close = [*get_close_matches(wanted, by_key, n=5, cutoff=0.6), *sorted(parts, key=len)]
    return ", ".join(f'"{by_key[k]}"' for k in list(dict.fromkeys(close))[:5])
