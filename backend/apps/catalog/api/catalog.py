from typing import Literal
from uuid import UUID

from django.conf import settings
from django.db import transaction
from django.db.models import Count, Q, QuerySet
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404
from ninja import File, Router, Status, UploadedFile

from apps.accounts.api.auth import current_user
from apps.accounts.selectors import require_admin
from apps.collection.selectors import terms as in_library
from apps.collection.services.access import get_library, require_contributor
from apps.core.api.errors import ErrorOut
from apps.providers.services import gtin

from .. import selectors
from ..models import Platform, Release, Work, WorkVideo
from ..schemas import (
    BarcodeIn,
    EditionOut,
    GameEntryOut,
    MergeWorkIn,
    MoveReleaseIn,
    PlatformDetailOut,
    PlatformGamesOut,
    PlatformIn,
    PlatformListOut,
    PlatformPatch,
    ReleaseIn,
    ReleaseOut,
    ReleasePatch,
    UsesOut,
    WorkOut,
    WorkPatch,
    WorkSummaryOut,
)
from ..selectors.terms import Edition, GameEntry, PlatformGames
from ..selectors.works import WorkSummary
from ..services import platforms as platform_service
from ..services import releases as service
from ..services import removal
from ..services import videos as video_service
from ..services.duplicate import duplicate_work
from ..services.merge import merge_works, move_release
from ..services.platforms import PICTURES
from ..services.review import require_edit

router = Router(tags=["catalog"])

ERRORS = {400: ErrorOut, 404: ErrorOut, 409: ErrorOut}


def releases() -> QuerySet[Release]:
    return Release.objects.select_related(
        "work", "platform__manufacturer", "publisher"
    ).prefetch_related(
        "work__genres",
        "work__developers",
        "work__series",
        "work__franchises",
        "barcodes",
        "developers",
    )


@router.get("platforms", response=list[PlatformListOut])
def list_platforms(request: HttpRequest, library: UUID | None = None) -> QuerySet[Platform]:
    """Every platform with its pictures, facts and number of games in the catalog; with
    `library` those it has copies for, and how many."""
    if library is not None:
        return in_library.platforms(get_library(current_user(request), library))
    return Platform.objects.select_related("manufacturer").annotate(
        game_count=Count("releases__work", distinct=True)
    )


# Platforms, like the whole catalog, are kept by admins.
@router.post("platforms", response={201: PlatformDetailOut, **ERRORS})
def create_platform(request: HttpRequest, payload: PlatformIn) -> Status[Platform]:
    require_admin(current_user(request))
    return Status(201, platform_service.create_platform(payload))


@router.get("platforms/{platform_id}", response={200: PlatformDetailOut, 404: ErrorOut})
def get_platform(request: HttpRequest, platform_id: UUID) -> Platform:
    return get_object_or_404(Platform, pk=platform_id)


@router.get("platforms/{platform_id}/games", response={200: PlatformGamesOut, 404: ErrorOut})
def platform_games(
    request: HttpRequest, platform_id: UUID, library: UUID | None = None
) -> PlatformGames:
    """Its games in the catalog, oldest first, and what they have in common; with
    `library` the copies there instead."""
    platform = get_object_or_404(Platform, pk=platform_id)
    if library is not None:
        return in_library.platform_copies(get_library(current_user(request), library), platform)
    return selectors.platform_games(platform)


@router.patch("platforms/{platform_id}", response={200: PlatformDetailOut, **ERRORS})
def update_platform(request: HttpRequest, platform_id: UUID, payload: PlatformPatch) -> Platform:
    require_admin(current_user(request))
    platform = get_object_or_404(Platform, pk=platform_id)
    return platform_service.update_platform(platform, payload)


@router.delete("platforms/{platform_id}", response={204: None, **ERRORS})
def delete_platform(request: HttpRequest, platform_id: UUID) -> Status[None]:
    require_admin(current_user(request))
    platform_service.delete_platform(get_object_or_404(Platform, pk=platform_id))
    return Status(204, None)


@router.post("platforms/{platform_id}/icon", response={200: PlatformDetailOut, **ERRORS})
def upload_platform_icon(
    request: HttpRequest, platform_id: UUID, file: File[UploadedFile]
) -> Platform:
    require_admin(current_user(request))
    return platform_service.set_icon(get_object_or_404(Platform, pk=platform_id), file)


@router.delete("platforms/{platform_id}/icon", response={200: PlatformDetailOut, **ERRORS})
def remove_platform_icon(request: HttpRequest, platform_id: UUID) -> Platform:
    require_admin(current_user(request))
    return platform_service.remove_icon(get_object_or_404(Platform, pk=platform_id))


@router.get("games", response=list[GameEntryOut])
def games(request: HttpRequest) -> list[GameEntry]:
    """Every game of the catalog, for its overview."""
    return selectors.catalog_games()


@router.get("editions", response=list[EditionOut])
def list_editions(request: HttpRequest, q: str = "", limit: int = 20) -> list[Edition]:
    """Edition labels in use (no entity of their own: free text with suggestions)."""
    return selectors.editions(q, max(1, min(limit, 100)))


@router.get("releases", response=list[ReleaseOut])
def search_releases(
    request: HttpRequest, q: str = "", platform: UUID | None = None
) -> QuerySet[Release]:
    """Search the shared catalog (title words or a barcode)."""
    queryset = releases()
    if platform:
        queryset = queryset.filter(platform_id=platform)
    code = gtin.normalize(q)
    if code:
        return queryset.filter(barcodes__code=code)
    for word in q.split():
        queryset = queryset.filter(Q(work__title__icontains=word) | Q(title__icontains=word))
    return queryset.distinct()[:50]


@router.post("releases", response={201: ReleaseOut, **ERRORS})
def create_release(request: HttpRequest, payload: ReleaseIn) -> Status[Release]:
    """A game no source knows, entered by hand: unreviewed until an admin approves it."""
    user = current_user(request)
    require_contributor(user)
    release = service.create_release(payload, user)
    return Status(201, releases().get(pk=release.pk))


@router.get("releases/{release_id}", response={200: ReleaseOut, 404: ErrorOut})
def get_release(request: HttpRequest, release_id: UUID) -> Release:
    return get_object_or_404(releases(), pk=release_id)


@router.patch("releases/{release_id}", response={200: ReleaseOut, **ERRORS})
def update_release(request: HttpRequest, release_id: UUID, payload: ReleasePatch) -> Release:
    release = get_object_or_404(releases(), pk=release_id)
    require_edit(current_user(request), release)
    with transaction.atomic():
        service.update_release(release, payload)
        if payload.platform_id:
            service.check_media(release.work)
    return releases().get(pk=release.pk)


@router.post("releases/{release_id}/cover", response={200: ReleaseOut, **ERRORS})
def upload_cover(request: HttpRequest, release_id: UUID, file: File[UploadedFile]) -> Release:
    release = get_object_or_404(releases(), pk=release_id)
    require_edit(current_user(request), release)
    service.set_cover(release, file, settings.COVER_MAX_MB)
    return releases().get(pk=release.pk)


@router.delete("releases/{release_id}/cover", response={200: ReleaseOut, **ERRORS})
def delete_cover(request: HttpRequest, release_id: UUID) -> Release:
    release = get_object_or_404(releases(), pk=release_id)
    require_edit(current_user(request), release)
    service.remove_cover(release)
    return releases().get(pk=release.pk)


@router.post("releases/{release_id}/barcodes", response={200: ReleaseOut, **ERRORS})
def add_barcode(request: HttpRequest, release_id: UUID, payload: BarcodeIn) -> Release:
    """Unreviewed until an admin approves it (unless an admin assigns it)."""
    user = current_user(request)
    require_contributor(user)
    release = get_object_or_404(releases(), pk=release_id)
    service.attach_barcode(release, payload.code, user, source="manual")
    return releases().get(pk=release.pk)


def works() -> QuerySet[Work]:
    return Work.objects.prefetch_related(
        "genres",
        "developers",
        "series",
        "franchises",
        "videos",
        "releases__platform__manufacturer",
        "releases__publisher",
        "releases__barcodes",
        "releases__work__genres",
        "releases__work__developers",
        "releases__work__series",
        "releases__work__franchises",
    )


@router.get("works/{work_id}", response={200: WorkOut, 404: ErrorOut})
def get_work(request: HttpRequest, work_id: UUID) -> Work:
    return get_object_or_404(works(), pk=work_id)


@router.patch("works/{work_id}", response={200: WorkOut, **ERRORS})
def update_work(request: HttpRequest, work_id: UUID, payload: WorkPatch) -> Work:
    work = get_object_or_404(Work, pk=work_id)
    require_edit(current_user(request), work)
    with transaction.atomic():
        service.update_work(work, payload)
        if payload.media_type:
            service.check_media(work)
    return works().get(pk=work_id)


@router.get("videos/{video_id}/image", response={200: None, 502: ErrorOut, **ERRORS})
def video_image(request: HttpRequest, video_id: UUID) -> HttpResponse:
    """A video's still, through the server."""
    content = video_service.still(get_object_or_404(WorkVideo, pk=video_id))
    response = HttpResponse(content, content_type="image/jpeg")
    response["Cache-Control"] = "private, max-age=604800"
    return response


@router.post("works/{work_id}/cover", response={200: WorkOut, **ERRORS})
def upload_work_cover(request: HttpRequest, work_id: UUID, file: File[UploadedFile]) -> Work:
    """A general cover for the game (key art), shown where a release has none."""
    work = get_object_or_404(Work, pk=work_id)
    require_edit(current_user(request), work)
    service.set_work_cover(work, file, settings.COVER_MAX_MB)
    return works().get(pk=work_id)


@router.delete("works/{work_id}/cover", response={200: WorkOut, 404: ErrorOut})
def delete_work_cover(request: HttpRequest, work_id: UUID) -> Work:
    work = get_object_or_404(Work, pk=work_id)
    require_edit(current_user(request), work)
    service.remove_work_cover(work)
    return works().get(pk=work_id)


@router.get("works", response=list[WorkSummaryOut])
def search_works(
    request: HttpRequest, q: str = "", exclude: UUID | None = None
) -> list[WorkSummary]:
    """Games by title words, for picking a move/merge target."""
    queryset = Work.objects.all()
    for word in q.split():
        queryset = queryset.filter(title__icontains=word)
    if exclude is not None:
        queryset = queryset.exclude(pk=exclude)
    return selectors.summaries(queryset.order_by("title")[:20])


@router.post("releases/{release_id}/move", response={200: ReleaseOut, **ERRORS})
def move(request: HttpRequest, release_id: UUID, payload: MoveReleaseIn) -> Release:
    """Move a release to another game, or make it a game of its own (no work_id)."""
    require_admin(current_user(request))
    release = get_object_or_404(Release, pk=release_id)
    target = get_object_or_404(Work, pk=payload.work_id) if payload.work_id else None
    move_release(release, target, payload.title)
    return releases().get(pk=release_id)


@router.post("works/{work_id}/duplicate", response={201: WorkOut, **ERRORS})
def duplicate(request: HttpRequest, work_id: UUID) -> Status[Work]:
    """The game and its releases once more, without covers, barcodes and copies."""
    user = current_user(request)
    require_admin(user)
    copy = duplicate_work(get_object_or_404(Work, pk=work_id), user)
    return Status(201, works().get(pk=copy.pk))


@router.post("works/{work_id}/merge", response={200: WorkOut, **ERRORS})
def merge(request: HttpRequest, work_id: UUID, payload: MergeWorkIn) -> Work:
    """Merge this game into the target: all releases (and so all copies) move there."""
    require_admin(current_user(request))
    source = get_object_or_404(Work, pk=work_id)
    target = get_object_or_404(Work, pk=payload.target_id)
    merge_works(source, target)
    return works().get(pk=target.pk)


@router.get("releases/{release_id}/uses", response={200: UsesOut, 404: ErrorOut})
def get_release_uses(request: HttpRequest, release_id: UUID) -> UsesOut:
    """What keeps this release from being deleted (admins)."""
    require_admin(current_user(request))
    return removal.release_uses(get_object_or_404(Release, pk=release_id))


@router.delete("releases/{release_id}", response={204: None, **ERRORS})
def delete_release(request: HttpRequest, release_id: UUID) -> Status[None]:
    require_admin(current_user(request))
    removal.delete_release(get_object_or_404(Release, pk=release_id))
    return Status(204, None)


@router.get("works/{work_id}/uses", response={200: UsesOut, 404: ErrorOut})
def get_work_uses(request: HttpRequest, work_id: UUID) -> UsesOut:
    """What keeps this game from being deleted (admins)."""
    require_admin(current_user(request))
    return removal.work_uses(get_object_or_404(Work, pk=work_id))


@router.delete("works/{work_id}", response={204: None, **ERRORS})
def delete_work(request: HttpRequest, work_id: UUID) -> Status[None]:
    require_admin(current_user(request))
    removal.delete_work(get_object_or_404(Work, pk=work_id))
    return Status(204, None)


def _picture_routes(slot: Literal["image", "photo", "frame"]) -> None:
    """Upload and remove the page's logo (`image`), photo of the device (`photo`) or the
    graphic of its boxes (`frame`)."""

    def upload(request: HttpRequest, platform_id: UUID, file: File[UploadedFile]) -> Platform:
        require_admin(current_user(request))
        platform = get_object_or_404(Platform, pk=platform_id)
        return platform_service.set_picture(platform, slot, file)

    def remove(request: HttpRequest, platform_id: UUID) -> Platform:
        require_admin(current_user(request))
        platform = get_object_or_404(Platform, pk=platform_id)
        return platform_service.remove_picture(platform, slot)

    for view, method in ((upload, "POST"), (remove, "DELETE")):
        router.add_api_operation(
            f"platforms/{{platform_id}}/{slot}",
            [method],
            view,
            response={200: PlatformDetailOut, **ERRORS},
            operation_id=f"{'upload' if method == 'POST' else 'remove'}_platform_{slot}",
        )


for _slot in PICTURES:
    _picture_routes(_slot)
