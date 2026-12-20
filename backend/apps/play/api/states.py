from uuid import UUID

from django.http import HttpRequest
from ninja import Router, Status

from apps.accounts.api.auth import current_user
from apps.core.api.errors import ErrorOut

from ..models import PlayState
from ..schemas import PlayStateIn, PlayStateOut
from ..selectors.states import states_of
from ..services import states as service

router = Router(tags=["play"])
ERRORS = {400: ErrorOut, 404: ErrorOut}


@router.get("", response=list[PlayStateOut])
def list_states(request: HttpRequest, work: UUID) -> list[PlayState]:
    """How far you are with a game: one entry per platform you said or played it on."""
    return list(states_of(current_user(request), [work]))


@router.put("{work_id}/{platform_id}", response={200: PlayStateOut, **ERRORS})
def set_state(
    request: HttpRequest, work_id: UUID, platform_id: UUID, payload: PlayStateIn
) -> PlayState:
    return service.set_state(current_user(request), work_id, platform_id, payload)


@router.delete("{work_id}/{platform_id}", response={204: None, **ERRORS})
def clear_state(request: HttpRequest, work_id: UUID, platform_id: UUID) -> Status[None]:
    """Back to unplayed, as if never said."""
    service.clear_state(current_user(request), work_id, platform_id)
    return Status(204, None)
