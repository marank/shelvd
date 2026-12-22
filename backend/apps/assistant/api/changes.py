"""Changes an AI model proposed, for the person to check and apply (session auth: a model's
access token gets nowhere near these)."""

from uuid import UUID

from django.http import HttpRequest
from ninja import Router, Status

from apps.accounts.api.auth import current_user
from apps.core.api.errors import ErrorOut

from ..schemas import ApplyIn, ChangeCountOut, ChangeSetOut, ChangeSummaryOut
from ..services import changes as service

router = Router(tags=["assistant"])
ERRORS = {403: ErrorOut, 404: ErrorOut}


@router.get("changes", response=list[ChangeSummaryOut])
def list_changes(request: HttpRequest) -> list[service.Summary]:
    """The person's own proposals: those waiting, then the ones applied last."""
    return service.overview(current_user(request))


@router.get("changes/count", response=ChangeCountOut)
def count_changes(request: HttpRequest) -> dict[str, int]:
    """How many are waiting."""
    return {"count": service.count_open(current_user(request))}


@router.get("changes/{change_set_id}", response={200: ChangeSetOut, **ERRORS})
def get_changes(request: HttpRequest, change_set_id: UUID) -> service.Preview:
    """What would change right now, old and new values side by side."""
    return service.dressed(service.preview(service.find(current_user(request), change_set_id)))


@router.post(
    "changes/{change_set_id}/apply",
    response={200: ChangeSetOut, 400: ErrorOut, 409: ErrorOut, **ERRORS},
)
def apply_changes(request: HttpRequest, change_set_id: UUID, payload: ApplyIn) -> service.Preview:
    """Carry out what was shown (`version`), without the entries in `skip`: all or nothing."""
    user = current_user(request)
    return service.dressed(
        service.apply(user, change_set_id, payload.version, payload.skip, payload.skip_view)
    )


@router.post("changes/{change_set_id}/discard", response={204: None, 409: ErrorOut, **ERRORS})
def discard_changes(request: HttpRequest, change_set_id: UUID) -> Status[None]:
    service.discard(current_user(request), change_set_id)
    return Status(204, None)
