"""The covers the editor saves together with everything else."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile, UploadedFile
from django.utils.translation import gettext as _
from ninja.errors import HttpError

from apps.accounts.models import User
from apps.accounts.selectors import require_admin
from apps.catalog.models import Release, Work
from apps.catalog.services import releases as catalog
from apps.core.services.images import check_image
from apps.providers.services import covers

from ..models import Item
from ..schemas import EditorIn, WithCover
from .access import require_contributor
from .items import set_item_cover


@dataclass(frozen=True)
class Picture:
    upload: UploadedFile[bytes]
    source: str


class Pictures:
    """What was loaded, by the edit it belongs to; None = the cover goes."""

    def __init__(self) -> None:
        self._of: dict[int, Picture | None] = {}

    def add(self, edit: WithCover, picture: Picture | None) -> None:
        self._of[id(edit)] = picture

    def store(self, edit: WithCover, target: Work | Release | Item) -> None:
        if id(edit) not in self._of:
            return
        picture = self._of[id(edit)]
        upload = picture.upload if picture else None
        source = picture.source if picture else ""
        size = settings.COVER_MAX_MB
        if isinstance(target, Item):
            set_item_cover(target, upload, size, source)
        elif isinstance(target, Work):
            if upload:
                catalog.set_work_cover(target, upload, size, source)
            else:
                catalog.remove_work_cover(target)
        elif upload:
            catalog.set_cover(target, upload, size, source)
        else:
            catalog.remove_cover(target)


def load(data: EditorIn, user: User, files: Sequence[UploadedFile[bytes]]) -> Pictures:
    """Every picture the save needs, checked; taking one from a source for the catalog is
    for admins, as in the cover search."""
    sent = {file.name: file for file in files}
    catalog_edits = [data.work, *data.releases, *data.new_releases]
    edits = [*catalog_edits, *data.items, *data.new_items]
    pictures = Pictures()
    for edit in edits:
        if edit is None or "cover" not in edit.model_fields_set:
            continue
        cover = edit.cover
        if cover is None:
            pictures.add(edit, None)
            continue
        if cover.token:
            require_contributor(user)
            if any(edit is one for one in catalog_edits):
                require_admin(user)
            content, content_type = covers.fetch(cover.token)
            upload: UploadedFile[bytes] | None = SimpleUploadedFile("cover", content, content_type)
            source = covers.source_of(cover.token)
        else:
            upload, source = sent.get(cover.upload), "upload"
        if upload is None:
            raise HttpError(400, _("The picture is missing."))
        check_image(upload, settings.COVER_MAX_MB)
        pictures.add(edit, Picture(upload, source))
    return pictures
