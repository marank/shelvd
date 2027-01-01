"""The release as a copy shows it: the catalog's values, with the copy's own title and
cover where it has them. Everything a copy is listed, sorted, grouped and filtered by reads
from here."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from apps.catalog.models import Release

if TYPE_CHECKING:
    from django.db.models.fields.files import ImageFieldFile

    from .item import Item


class ShownRelease:
    """Reads like a `Release`; only title and cover may come from the copy."""

    def __init__(self, item: Item) -> None:
        self._item = item
        self._release: Release = item.release

    def __getattr__(self, name: str) -> Any:
        return getattr(self._release, name)

    @property
    def display_title(self) -> str:
        return self._item.title or self._release.display_title

    @property
    def title_to_sort(self) -> str:
        return self._item.title_to_sort

    @property
    def title(self) -> str:
        return self._item.title or self._release.title

    @property
    def cover(self) -> ImageFieldFile:
        return self._item.cover or self._release.cover

    @property
    def cover_url(self) -> str | None:
        return self._item.cover_url

    @property
    def cover_aspect(self) -> float | None:
        return self._item.cover_aspect

    @property
    def cover_source(self) -> str:
        return "copy" if self._item.cover else self._release.cover_source
