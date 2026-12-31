from datetime import date
from typing import Any, Literal
from uuid import UUID

from ninja import Schema

from ..models import DatePrecision, MediaType, Release, ReviewStatus, Work, WorkVideo
from ..selectors.play_times import PlayTimes, entered
from ..selectors.videos import in_order
from .fact import PlayTimesIn, PlayTimesOut
from .release import ReleaseOut, _can_edit
from .term import TermOut, TermRef
from .video import VideoIn, VideoOut

LanguageKind = Literal["audio", "subtitles", "interface"]


class WorkOut(Schema):
    id: UUID
    title: str
    media_type: MediaType
    summary: str  # in the reader's language, else another
    summary_language: str  # which one ("" without any)
    summaries: dict[str, str]  # every language's, for editing
    remarks: dict[str, str]  # more about the game alone, by language
    # With ids: the edit form picks these (TermRef); names alone are on ReleaseOut.
    series: list[TermOut]
    franchises: list[TermOut]
    first_release_date: date | None  # first day of the period
    first_release_precision: DatePrecision
    genres: list[TermOut]
    developers: list[TermOut]
    # How it's played, in IGDB's English names.
    game_modes: list[str]
    perspectives: list[str]
    languages: dict[str, list[str]]
    cover_url: str | None  # its own cover, else the first release cover
    cover_aspect: float | None
    has_cover: bool  # a cover of its own (key art)
    # Ids at external sources ({"igdb": "1029"}): which game a source matched.
    external_ids: dict[str, str | int]
    releases: list[ReleaseOut]
    review_status: ReviewStatus
    can_edit: bool
    # Play times an admin entered by hand (source "manual"); they go before any source's.
    play_times: PlayTimesOut
    # Trailers first; hidden ones too, for the editor.
    videos: list[VideoOut]

    @staticmethod
    def resolve_videos(obj: Work) -> list[WorkVideo]:
        return in_order(obj.videos.all())

    @staticmethod
    def resolve_play_times(obj: Work) -> PlayTimes:
        return entered(obj.facts.all())

    @staticmethod
    def resolve_can_edit(obj: Work, context: Any) -> bool:
        return _can_edit(obj, context)

    @staticmethod
    def resolve_cover_url(obj: Work) -> str | None:
        return obj.shown_cover()[0]

    @staticmethod
    def resolve_cover_aspect(obj: Work) -> float | None:
        return obj.shown_cover()[1]

    @staticmethod
    def resolve_has_cover(obj: Work) -> bool:
        return bool(obj.cover)

    @staticmethod
    def resolve_releases(obj: Work) -> list[Release]:
        return sorted(obj.releases.all(), key=lambda r: (r.sort_date, r.platform.name))


class WorkPatch(Schema):
    title: str | None = None
    media_type: MediaType | None = None
    # Texts by language ("de", "pt-BR"); one left out stays, an empty one removes it.
    summaries: dict[str, str] | None = None
    remarks: dict[str, str] | None = None
    series: list[TermRef] | None = None
    franchises: list[TermRef] | None = None
    first_release_date: date | None = None
    first_release_precision: DatePrecision | None = None
    genres: list[TermRef] | None = None
    developers: list[TermRef] | None = None
    game_modes: list[str] | None = None
    perspectives: list[str] | None = None
    # Language (IGDB's English name) → what of the game is in it.
    languages: dict[str, list[LanguageKind]] | None = None
    # All three at once: what is left empty is not entered any more.
    play_times: PlayTimesIn | None = None
    # All of them: one of an admin's own that is left out goes, a source's is hidden.
    videos: list[VideoIn] | None = None
