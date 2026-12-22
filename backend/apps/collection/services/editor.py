"""Saving the editor: a game, its releases and copies in one go – all of it or nothing."""

from __future__ import annotations

from django.db import transaction
from django.utils.translation import gettext as _
from ninja.errors import HttpError

from apps.accounts.models import User
from apps.catalog.models import Work
from apps.catalog.schemas import ReleasePatch
from apps.catalog.services import releases as catalog
from apps.catalog.services.review import require_edit

from ..models import Item
from ..schemas import EditorIn, ItemEdit, ItemPatch, ReleaseEdit
from .access import get_library
from .items import update_item


@transaction.atomic
def save(work: Work, data: EditorIn, user: User) -> None:
    # The game first: a release's title is compared with the game's.
    if data.work is not None:
        require_edit(user, work)
        catalog.update_work(work, data.work)
    for release in data.releases:
        _save_release(work, release, user)
    for item in data.items:
        _save_item(work, item, user)


def _save_release(work: Work, data: ReleaseEdit, user: User) -> None:
    release = work.releases.filter(pk=data.id).first()
    if release is None:
        raise HttpError(400, _("Unknown release."))
    require_edit(user, release)
    release.work = work
    fields = data.model_dump(exclude_unset=True, exclude={"id", "barcodes"})
    catalog.update_release(release, ReleasePatch(**fields))
    if data.barcodes is not None:
        catalog.set_barcodes(release, data.barcodes, user)


def _save_item(work: Work, data: ItemEdit, user: User) -> None:
    item = Item.objects.filter(pk=data.id, release__work=work).first()
    if item is None:
        raise HttpError(400, _("Unknown item."))
    item.library = get_library(user, item.library_id, need="editor")
    update_item(item, ItemPatch(**data.model_dump(exclude_unset=True, exclude={"id"})))
