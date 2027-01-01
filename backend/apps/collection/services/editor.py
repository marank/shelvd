"""Saving the editor: a game, its releases and copies in one go – all of it or nothing."""

from __future__ import annotations

from collections.abc import Sequence

from django.core.files.uploadedfile import UploadedFile
from django.db import transaction
from django.utils.translation import gettext as _
from ninja.errors import HttpError

from apps.accounts.models import User
from apps.catalog.models import Release, Work
from apps.catalog.schemas import ReleasePatch, WorkPatch
from apps.catalog.services import releases as catalog
from apps.catalog.services.review import require_edit, stamp
from apps.play.schemas import PlayStateIn
from apps.play.services import ratings, states

from ..models import Item
from ..schemas import (
    EditorIn,
    ItemEdit,
    ItemNew,
    ItemPatch,
    OwnEdit,
    ReleaseEdit,
    ReleaseNew,
    WithCover,
)
from . import editor_covers
from .access import get_library, require_contributor
from .items import update_item


def save(
    work: Work, data: EditorIn, user: User, files: Sequence[UploadedFile[bytes]] = ()
) -> tuple[list[Release], list[Item]]:
    """Returns the releases and the copies that were added."""
    # Loaded and checked before anything changes: a file that is replaced is gone for good.
    pictures = editor_covers.load(data, user, files)
    with transaction.atomic():
        return _save(work, data, user, pictures)


def _save(
    work: Work, data: EditorIn, user: User, pictures: editor_covers.Pictures
) -> tuple[list[Release], list[Item]]:
    covered: list[tuple[WithCover, Work | Release | Item]] = []
    # The game first: a release's title is compared with the game's.
    if data.work is not None:
        require_edit(user, work)
        fields = data.work.model_dump(exclude_unset=True, exclude={"cover"})
        catalog.update_work(work, WorkPatch(**fields))
        covered.append((data.work, work))
    covered += [(release, _save_release(work, release, user)) for release in data.releases]
    added = [_add_release(work, release, user) for release in data.new_releases]
    covered += [(item, _save_item(work, item, user)) for item in data.items]
    for made, new in zip(added, data.new_releases, strict=True):
        for item_id in new.item_ids:
            _save_item(work, ItemEdit(id=item_id, release_id=made.pk), user)
    copies = [_add_item(work, item, user) for item in data.new_items]
    if data.own is not None:
        _save_own(work, data.own, user)
    covered += zip(data.new_releases, added, strict=True)
    covered += zip(data.new_items, copies, strict=True)
    platforms = [
        *(r.platform_id for r in data.releases),
        *(r.platform_id for r in data.new_releases),
    ]
    if any(platforms) or (data.work is not None and data.work.media_type):
        catalog.check_media(work)
    # Last: nothing else can fail any more.
    for edit, target in covered:
        pictures.store(edit, target)
    return added, copies


def _save_release(work: Work, data: ReleaseEdit, user: User) -> Release:
    release = work.releases.filter(pk=data.id).first()
    if release is None:
        raise HttpError(400, _("Unknown release."))
    require_edit(user, release)
    release.work = work
    fields = data.model_dump(exclude_unset=True, exclude={"id", "barcodes", "cover"})
    catalog.update_release(release, ReleasePatch(**fields))
    if data.barcodes is not None:
        catalog.set_barcodes(release, data.barcodes, user)
    return release


def _add_release(work: Work, data: ReleaseNew, user: User) -> Release:
    require_contributor(user)
    release = Release(work=work)
    stamp(release, user)
    fields = data.model_dump(exclude_unset=True, exclude={"barcodes", "item_ids", "cover"})
    catalog.update_release(release, ReleasePatch(**fields))
    catalog.set_barcodes(release, data.barcodes, user)
    return release


def _save_item(work: Work, data: ItemEdit, user: User) -> Item:
    item = Item.objects.filter(pk=data.id, release__work=work).first()
    if item is None:
        raise HttpError(400, _("Unknown item."))
    item.library = get_library(user, item.library_id, need="editor")
    fields = data.model_dump(exclude_unset=True, exclude={"id", "cover"})
    return update_item(item, ItemPatch(**fields))


def _add_item(work: Work, data: ItemNew, user: User) -> Item:
    release = work.releases.filter(pk=data.release_id).first()
    if release is None:
        raise HttpError(400, _("Unknown release."))
    item = Item(library=get_library(user, data.library_id, need="editor"), release=release)
    fields = data.model_dump(exclude_unset=True, exclude={"library_id", "release_id", "cover"})
    return update_item(item, ItemPatch(**fields))


def _save_own(work: Work, data: OwnEdit, user: User) -> None:
    """Play status and rating: the person's, so nobody has to allow it."""
    if data.rating is not None:
        ratings.set_rating(user, work.pk, data.rating.rating)
    elif "rating" in data.model_fields_set:
        ratings.clear_rating(user, work.pk)
    for state in data.states:
        fields = state.model_dump(exclude={"platform_id"})
        states.set_state(user, work.pk, state.platform_id, PlayStateIn(**fields))
