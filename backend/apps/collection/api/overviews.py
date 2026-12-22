from uuid import UUID

from django.db.models import QuerySet
from django.http import HttpRequest
from django.shortcuts import get_object_or_404
from ninja import Router, Status

from apps.accounts.api.auth import current_user
from apps.core.api.errors import ErrorOut

from ..models import Overview
from ..schemas import OverviewIn, OverviewOut, OverviewPatch
from ..services import overviews
from ..services.access import get_library

router = Router(tags=["overviews"])
ERRORS = {400: ErrorOut, 403: ErrorOut, 404: ErrorOut}


@router.get("{library_id}/overviews", response={200: list[OverviewOut], **ERRORS})
def list_overviews(request: HttpRequest, library_id: UUID) -> QuerySet[Overview]:
    user = current_user(request)
    return Overview.objects.filter(library=get_library(user, library_id), user=user)


@router.post("{library_id}/overviews", response={201: OverviewOut, **ERRORS})
def create_overview(
    request: HttpRequest, library_id: UUID, payload: OverviewIn
) -> Status[Overview]:
    user = current_user(request)
    library = get_library(user, library_id)
    return Status(201, overviews.create(library, user, payload))


@router.patch("{library_id}/overviews/{overview_id}", response={200: OverviewOut, **ERRORS})
def update_overview(
    request: HttpRequest, library_id: UUID, overview_id: UUID, payload: OverviewPatch
) -> Overview:
    user = current_user(request)
    overview = get_object_or_404(
        Overview, pk=overview_id, library=get_library(user, library_id), user=user
    )
    overviews.check(
        payload.group_by, payload.filters, payload.sort, payload.fields, payload.section
    )
    for name, value in payload.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(overview, name, value)
    overview.save()
    return overview


@router.delete("{library_id}/overviews/{overview_id}", response={204: None, **ERRORS})
def delete_overview(request: HttpRequest, library_id: UUID, overview_id: UUID) -> Status[None]:
    user = current_user(request)
    get_object_or_404(
        Overview, pk=overview_id, library=get_library(user, library_id), user=user
    ).delete()
    return Status(204, None)
