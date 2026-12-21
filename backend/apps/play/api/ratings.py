from uuid import UUID

from django.http import HttpRequest
from ninja import Router, Status

from apps.accounts.api.auth import current_user
from apps.core.api.errors import ErrorOut

from ..schemas import PlayRatingIn, PlayRatingOut
from ..selectors.ratings import ratings_of
from ..services import ratings as service

router = Router(tags=["play"])
ERRORS = {400: ErrorOut, 404: ErrorOut}


@router.get("{work_id}", response=PlayRatingOut)
def get_rating(request: HttpRequest, work_id: UUID) -> dict[str, object]:
    """How much you liked a game (1–10), yours alone."""
    return {"work_id": work_id, "rating": ratings_of(current_user(request), [work_id]).get(work_id)}


@router.put("{work_id}", response={200: PlayRatingOut, **ERRORS})
def set_rating(request: HttpRequest, work_id: UUID, payload: PlayRatingIn) -> dict[str, object]:
    entry = service.set_rating(current_user(request), work_id, payload.rating)
    return {"work_id": entry.work_id, "rating": entry.rating}


@router.delete("{work_id}", response={204: None})
def clear_rating(request: HttpRequest, work_id: UUID) -> Status[None]:
    """Not rated, as if never said."""
    service.clear_rating(current_user(request), work_id)
    return Status(204, None)
