from typing import Self
from uuid import UUID

from ninja import Schema
from pydantic import model_validator

from apps.catalog.schemas import ReleasePatch, WorkPatch
from apps.play.schemas import PlayStateIn, WorkRatingIn

from .item import ItemPatch


class CoverEdit(Schema):
    """A new cover: a file sent along, by its name, or a cover search's token."""

    upload: str = ""
    token: str = ""

    @model_validator(mode="after")
    def one_of_them(self) -> Self:
        if bool(self.upload) == bool(self.token):
            raise ValueError("Either upload or token.")
        return self


class WithCover(Schema):
    cover: CoverEdit | None = None  # null removes it, left out leaves it


class WorkEdit(WithCover, WorkPatch):
    pass


class ReleaseEdit(WithCover, ReleasePatch):
    id: UUID
    barcodes: list[str] | None = None  # all of them: one left out is removed


class ReleaseNew(WithCover, ReleasePatch):
    """A further release of the game."""

    platform_id: UUID
    barcodes: list[str] = []
    item_ids: list[UUID] = []  # copies of the game that turned out to be this one


class ItemEdit(WithCover, ItemPatch):
    id: UUID


class ItemNew(WithCover, ItemPatch):
    """A further copy of one of the game's releases."""

    library_id: UUID
    release_id: UUID


class PlayStateEdit(PlayStateIn):
    platform_id: UUID


class OwnEdit(Schema):
    """What the person says of the game for themselves alone."""

    rating: WorkRatingIn | None = None  # null takes it back, left out leaves it
    states: list[PlayStateEdit] = []


class EditorIn(Schema):
    """What the editor of a game changed, on every level at once. Only what is sent changes."""

    work: WorkEdit | None = None
    releases: list[ReleaseEdit] = []
    new_releases: list[ReleaseNew] = []
    items: list[ItemEdit] = []
    new_items: list[ItemNew] = []
    own: OwnEdit | None = None


class EditorOut(Schema):
    """The releases and copies that were added, in the order they were sent."""

    added: list[UUID]
    added_items: list[UUID]
