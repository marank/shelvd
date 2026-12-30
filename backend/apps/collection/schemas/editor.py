from uuid import UUID

from ninja import Schema

from apps.catalog.schemas import ReleasePatch, WorkPatch
from apps.play.schemas import PlayRatingIn, PlayStateIn

from .item import ItemPatch


class ReleaseEdit(ReleasePatch):
    id: UUID
    barcodes: list[str] | None = None  # all of them: one left out is removed


class ReleaseNew(ReleasePatch):
    """A further release of the game."""

    platform_id: UUID
    barcodes: list[str] = []
    item_ids: list[UUID] = []  # copies of the game that turned out to be this one


class ItemEdit(ItemPatch):
    id: UUID


class ItemNew(ItemPatch):
    """A further copy of one of the game's releases."""

    library_id: UUID
    release_id: UUID


class PlayStateEdit(PlayStateIn):
    platform_id: UUID


class OwnEdit(Schema):
    """What the person says of the game for themselves alone."""

    rating: PlayRatingIn | None = None  # null takes it back, left out leaves it
    states: list[PlayStateEdit] = []


class EditorIn(Schema):
    """What the editor of a game changed, on every level at once. Only what is sent changes."""

    work: WorkPatch | None = None
    releases: list[ReleaseEdit] = []
    new_releases: list[ReleaseNew] = []
    items: list[ItemEdit] = []
    new_items: list[ItemNew] = []
    own: OwnEdit | None = None


class EditorOut(Schema):
    """The releases and copies that were added, in the order they were sent."""

    added: list[UUID]
    added_items: list[UUID]
