from datetime import datetime

from ninja import Schema
from pydantic import Field

MAX_HOURS = 20_000


class PlayTimesOut(Schema):
    """How long a game takes, in hours, and where that is from (`manual`: entered by an
    admin; `hltb`: once read from HowLongToBeat; `igdb`)."""

    source: str
    main: float | None  # the story
    extra: float | None  # with extras
    complete: float | None  # everything


class PlayTimesIn(Schema):
    """Play times entered by hand, in hours; null or 0 = not entered."""

    main: float | None = Field(default=None, ge=0, le=MAX_HOURS)
    extra: float | None = Field(default=None, ge=0, le=MAX_HOURS)
    complete: float | None = Field(default=None, ge=0, le=MAX_HOURS)


class FactOut(Schema):
    """A cached fact of a game from one source (OpenCritic, IGDB …)."""

    source: str
    title: str
    url: str
    values: dict[str, float]
    status: str
    pinned: bool
    fetched_at: datetime | None
