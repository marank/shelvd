"""New arrivals (`/api/drafts`): games a person collected, but hasn't saved yet."""

from uuid import UUID

from django.db.models import QuerySet
from django.http import HttpRequest
from ninja import Router, Status

from apps.accounts.api.auth import current_user
from apps.core.api.errors import ErrorOut

from ..models import Draft
from ..schemas import DraftIn, DraftOut
from ..services import drafts

router = Router(tags=["drafts"])


@router.get("", response=list[DraftOut])
def list_drafts(request: HttpRequest, library_id: UUID | None = None) -> QuerySet[Draft]:
    """One's own for a library, newest first."""
    own = Draft.objects.filter(user=current_user(request))
    return own.filter(library=library_id) if library_id else own.filter(library=None)


@router.put("{key}", response={200: DraftOut, 400: ErrorOut, 404: ErrorOut})
def keep_draft(request: HttpRequest, key: str, payload: DraftIn) -> Draft:
    """Adds it, or changes the one of that key."""
    return drafts.keep(current_user(request), key, payload.library_id, payload.payload)


@router.delete("{key}", response={204: None})
def drop_draft(request: HttpRequest, key: str) -> Status[None]:
    Draft.objects.filter(user=current_user(request), key=key).delete()
    return Status(204, None)
