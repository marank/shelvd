"""The game a question was asked beside: the page or copy the person had open, shown to
them as an attachment they can take off. The browser sends only which one it is; what the
model is told of it comes from here."""

from __future__ import annotations

from apps.catalog.models import Release, Work
from apps.collection.models import Item, Library

from ..schemas import AttachedGame


def describe(attached: AttachedGame, library: Library) -> str:
    """It in words for the model, '' if there is no such game (any more) or the copy is
    not in `library`."""
    if attached.kind == "work":
        work = Work.objects.filter(pk=attached.id).first()
        return f"{work.title} (game id {work.pk})" if work else ""
    if attached.kind == "release":
        release = Release.objects.select_related("work", "platform").filter(pk=attached.id).first()
        return _released(release.work.title, release) if release else ""
    item = (
        Item.objects.select_related("release__work", "release__platform")
        .filter(library=library, pk=attached.id)
        .first()
    )
    if item is None:
        return ""
    return f"{_released(item.display_title, item.release)}, this copy: copy_id {item.pk}"


def _released(title: str, release: Release) -> str:
    return f"{title} (game id {release.work_id}) on {release.platform.name}"
