from typing import Any

from django.core.files.uploadedfile import SimpleUploadedFile, UploadedFile
from django.db import transaction
from django.utils.timezone import localdate
from django.utils.translation import gettext as _
from ninja.errors import HttpError

from apps.catalog.models import COVER_FIELDS, Release
from apps.core.services import remote
from apps.core.services.files import delete_files_on_commit
from apps.core.services.images import store_image
from apps.core.services.language import merge_descriptions
from apps.providers.services import covers

from ..models import Item, Library, Location, Person, Tag
from ..schemas import ItemIn, ItemPatch
from ..signals import item_moved


def _resolve_refs(library: Library, data: dict[str, Any]) -> dict[str, Any]:
    """Replace *_id fields by objects, making sure they belong to this library."""
    values = dict(data)
    if "release_id" in values:
        release = Release.objects.filter(pk=values.pop("release_id")).first()
        if release is None:
            raise HttpError(400, _("Unknown release."))
        values["release"] = release
    if "location_id" in values:
        values["location"] = _in_library(
            Location, values.pop("location_id"), library, _("Unknown location.")
        )
    if "owner_id" in values:
        values["owner"] = _in_library(Person, values.pop("owner_id"), library, _("Unknown person."))
    if "title_override" in values:  # the API's name for it, beside the title shown
        title = values.pop("title_override")
        values["title"] = title.strip() if title is not None else None
    for choice in ("condition", "completeness"):
        if choice in values and values[choice] is None:
            values[choice] = ""
    return values


def _date_value(values: dict[str, Any], present: Any = None) -> None:
    """A new value is today's unless it says of when; no value has no date."""
    if "current_value" not in values or values["current_value"] == present:
        return
    if values["current_value"] is None:
        values["valued_on"] = None
    elif values.get("valued_on") is None:
        values["valued_on"] = localdate()


def _in_library[M: (Location, Person)](
    model: type[M], pk: Any, library: Library, unknown: str
) -> M | None:
    """The library's location or person with this id; None for no id."""
    if not pk:
        return None
    found = model.objects.filter(pk=pk, library=library).first()
    if found is None:
        raise HttpError(400, unknown)
    return found


def set_item_cover(
    item: Item, upload: UploadedFile[bytes] | None, max_mb: int, source: str = "upload"
) -> Item:
    """Own cover for this copy; None removes it (the catalog cover shows again)."""
    if upload is None:
        item.cover.delete(save=False)
    else:
        store_image(item.cover, upload, max_mb)
    item.cover_source = source if upload else ""
    item.save(update_fields=[*COVER_FIELDS, "updated_at"])
    return item


def set_item_cover_from(item: Item, token: str, max_mb: int) -> Item:
    """Own cover for this copy from a covers source candidate (see providers.covers)."""
    content, content_type = covers.fetch(token)
    extension = covers.IMAGE_TYPES[content_type]
    upload = SimpleUploadedFile(f"cover.{extension}", content, content_type=content_type)
    return set_item_cover(item, upload, max_mb, covers.source_of(token))


def set_item_cover_from_url(item: Item, url: str, max_mb: int, trim: bool = True) -> Item:
    """Own cover for this copy from an address somebody pasted (a shop's photo of the box)."""
    return set_item_cover(item, remote.cover_from(url, max_mb, trim), max_mb, "link")


def reset_overrides(item: Item) -> Item:
    """Everything as the release again: title and cover."""
    if item.cover:
        set_item_cover(item, None, 0)
    item.title = ""
    item.save()
    return item


def set_tags(item: Item, names: list[str]) -> None:
    """Replace the item's tags; unknown names become tags of its library."""
    clean = sorted({n.strip()[:100] for n in names if n.strip()})
    item.tags.set([Tag.objects.get_or_create(library_id=item.library_id, name=n)[0] for n in clean])


def create_item(library: Library, data: ItemIn) -> Item:
    values = _resolve_refs(library, data.model_dump(exclude={"tags"}))
    _date_value(values)
    item = Item.objects.create(library=library, **values)
    set_tags(item, data.tags)
    return item


@transaction.atomic
def update_item(item: Item, data: ItemPatch) -> Item:
    values = _resolve_refs(item.library, data.model_dump(exclude_unset=True, exclude={"tags"}))
    if values.get("release") is None:
        values.pop("release", None)
    for name in ("format", "status", "notes", "title"):
        if name in values and values[name] is None:
            values.pop(name)
    if "remarks" in values:
        values["remarks"] = merge_descriptions(item.remarks, values["remarks"] or {})
    _date_value(values, item.current_value)
    previous = item.release
    for name, value in values.items():
        setattr(item, name, value)
    item.save()
    if data.tags is not None:
        set_tags(item, data.tags)
    if item.release_id != previous.pk:
        item_moved.send(sender=Item, item=item, previous=previous)
    return item


@transaction.atomic
def delete_item(item: Item) -> None:
    """The copy, its loans and its own cover file (removed once the deletion is committed)."""
    delete_files_on_commit([item.cover])
    item.delete()
