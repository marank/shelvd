from uuid import UUID

from ninja import Schema

from apps.catalog.schemas import ReleasePatch, WorkPatch

from .item import ItemPatch


class ReleaseEdit(ReleasePatch):
    id: UUID
    barcodes: list[str] | None = None  # all of them: one left out is removed


class ItemEdit(ItemPatch):
    id: UUID


class EditorIn(Schema):
    """What the editor of a game changed, on every level at once. Only what is sent changes."""

    work: WorkPatch | None = None
    releases: list[ReleaseEdit] = []
    items: list[ItemEdit] = []
