"""The editor's save (mounted under /api/editor): one request for every level."""

from uuid import UUID

from django.http import HttpRequest
from django.shortcuts import get_object_or_404
from ninja import File, Router
from ninja.files import UploadedFile

from apps.accounts.api.auth import current_user
from apps.catalog.models import Release, Work
from apps.core.api.errors import ErrorOut

from ..models import Item
from ..schemas import EditorIn, EditorOut
from ..services import editor as service

router = Router(tags=["editor"])


@router.patch(
    "{work_id}",
    response={200: EditorOut, 400: ErrorOut, 403: ErrorOut, 404: ErrorOut, 409: ErrorOut},
)
def save(request: HttpRequest, work_id: UUID, payload: EditorIn) -> EditorOut:
    """Change a game, its releases and copies together; if one can't be saved, none is."""
    work = get_object_or_404(Work, pk=work_id)
    return _answer(service.save(work, payload, current_user(request)))


@router.post(
    "{work_id}",
    response={200: EditorOut, 400: ErrorOut, 403: ErrorOut, 404: ErrorOut, 409: ErrorOut},
)
def save_with_files(
    request: HttpRequest, work_id: UUID, payload: EditorIn, files: File[list[UploadedFile]]
) -> EditorOut:
    """The same with new covers as files; `cover.upload` names the one it means."""
    work = get_object_or_404(Work, pk=work_id)
    return _answer(service.save(work, payload, current_user(request), files))


def _answer(saved: tuple[list[Release], list[Item]]) -> EditorOut:
    added, copies = saved
    return EditorOut(added=[one.pk for one in added], added_items=[one.pk for one in copies])
