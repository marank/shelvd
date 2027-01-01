from uuid import UUID

from django.http import HttpRequest
from ninja import Router, Status

from apps.accounts.api.auth import current_user
from apps.core.api.errors import ErrorOut

from ..models import SavedView
from ..schemas import OverviewHidden, OverviewIn, OverviewOut, OverviewPatch
from ..services import overviews
from ..services.access import get_library
from ..services.shared_views import visible_overview, visible_overviews

router = Router(tags=["overviews"])
ERRORS = {400: ErrorOut, 403: ErrorOut, 404: ErrorOut}


@router.get("{library_id}/overviews", response={200: list[OverviewOut], **ERRORS})
def list_overviews(request: HttpRequest, library_id: UUID) -> list[OverviewOut]:
    """The person's own views, then those other members share with everybody."""
    user = current_user(request)
    return visible_overviews(get_library(user, library_id), user)


@router.post("{library_id}/overviews", response={201: OverviewOut, **ERRORS})
def create_overview(
    request: HttpRequest, library_id: UUID, payload: OverviewIn
) -> Status[OverviewOut]:
    user = current_user(request)
    library = get_library(user, library_id)
    made = overviews.create(library, user, payload)
    return Status(201, visible_overview(library, user, made.pk))


@router.patch("{library_id}/overviews/{overview_id}", response={200: OverviewOut, **ERRORS})
def update_overview(
    request: HttpRequest, library_id: UUID, overview_id: UUID, payload: OverviewPatch
) -> OverviewOut:
    """One's own view; of somebody else's the library's owner may only end the sharing."""
    user = current_user(request)
    library = get_library(user, library_id)
    before = visible_overview(library, user, overview_id)
    overviews.update(SavedView.objects.get(pk=overview_id), user, payload)
    if not before.mine:
        # No longer shared: gone for the one who asked.
        return before.model_copy(update={"shared": False})
    return visible_overview(library, user, overview_id)


@router.put("{library_id}/overviews/{overview_id}/hidden", response={204: None, **ERRORS})
def hide_overview(
    request: HttpRequest, library_id: UUID, overview_id: UUID, payload: OverviewHidden
) -> Status[None]:
    """A shared view the person doesn't want in their sidebar, or wants back."""
    user = current_user(request)
    visible_overview(get_library(user, library_id), user, overview_id)
    overviews.hide(SavedView.objects.get(pk=overview_id), user, payload.hidden)
    return Status(204, None)


@router.delete("{library_id}/overviews/{overview_id}", response={204: None, **ERRORS})
def delete_overview(request: HttpRequest, library_id: UUID, overview_id: UUID) -> Status[None]:
    user = current_user(request)
    library = get_library(user, library_id)
    visible_overview(library, user, overview_id)
    overviews.delete(SavedView.objects.get(pk=overview_id), user)
    return Status(204, None)
