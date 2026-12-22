"""How long a game takes, from the facts kept for it (`WorkFact`).

Several sources may know: what an admin entered by hand, what was once read from
HowLongToBeat (not asked any more – its values stay), and the metadata source's own
times. The first of them that has any time counts, with all its times: mixing the main
story of one with the extras of another would give figures that don't fit each other.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from ..models import WorkFact

MANUAL = "manual"
SOURCES = (MANUAL, "hltb", "igdb")
NAMES = ("main", "extra", "complete")  # hours: the story, with extras, everything


@dataclass(frozen=True)
class PlayTimes:
    source: str
    main: float | None = None
    extra: float | None = None
    complete: float | None = None


def times_of(fact: WorkFact) -> dict[str, float]:
    """A fact's play times, those it has."""
    return {
        name: float(fact.values[name])
        for name in NAMES
        if isinstance(fact.values.get(name), (int, float)) and fact.values[name] > 0
    }


def play_times(facts: Iterable[WorkFact]) -> PlayTimes | None:
    """The play times that count among a game's facts (prefetched: `work.facts.all()`)."""
    by_source = {fact.source: fact for fact in facts if fact.source in SOURCES}
    for source in SOURCES:
        if source in by_source and (times := times_of(by_source[source])):
            return PlayTimes(source, **times)
    return None


def entered(facts: Iterable[WorkFact]) -> PlayTimes:
    """What was entered by hand, empty where nothing was."""
    fact = next((fact for fact in facts if fact.source == MANUAL), None)
    return PlayTimes(MANUAL, **(times_of(fact) if fact else {}))
