"""The editor's save (mounted under /api/editor): one request for every level."""

from uuid import UUID

from django.http import HttpRequest
from django.shortcuts import get_object_or_404
from ninja import Router, Status

from apps.accounts.api.auth import current_user
from apps.catalog.models import Work
from apps.core.api.errors import ErrorOut

from ..schemas import EditorIn
from ..services import editor as service

router = Router(tags=["editor"])


@router.patch(
    "{work_id}",
    response={204: None, 400: ErrorOut, 403: ErrorOut, 404: ErrorOut, 409: ErrorOut},
)
def save(request: HttpRequest, work_id: UUID, payload: EditorIn) -> Status[None]:
    """Change a game, its releases and copies together; if one can't be saved, none is."""
    service.save(get_object_or_404(Work, pk=work_id), payload, current_user(request))
    return Status(204, None)
