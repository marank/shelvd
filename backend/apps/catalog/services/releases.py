"""Creating and editing catalog entries by hand, and attaching barcodes and covers."""

from __future__ import annotations

from uuid import UUID

from django.core.files.uploadedfile import UploadedFile
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext as _
from ninja.errors import HttpError

from apps.accounts.models import User
from apps.core.services import remote
from apps.core.services.images import store_image
from apps.core.services.language import merge_descriptions
from apps.providers.services import gtin

from ..models import (
    COVER_FIELDS,
    Barcode,
    Company,
    Franchise,
    Genre,
    Platform,
    Release,
    Series,
    Work,
    WorkFact,
)
from ..schemas import PlayTimesIn, ReleaseIn, ReleasePatch, WorkPatch
from ..selectors.play_times import MANUAL, NAMES
from . import terms, videos
from .review import stamp


def _platform(platform_id: UUID) -> Platform:
    platform = Platform.objects.filter(pk=platform_id).first()
    if platform is None:
        raise HttpError(400, _("Unknown platform."))
    return platform


@transaction.atomic
def create_release(data: ReleaseIn, user: User) -> Release:
    title = data.title.strip()
    if not title:
        raise HttpError(400, _("A title is required."))
    if data.work_id:
        work = Work.objects.filter(pk=data.work_id).first()
        if work is None:
            raise HttpError(400, _("Unknown work."))
    else:
        work = Work(title=title, summaries=merge_descriptions({}, data.summaries))
        stamp(work, user)
        work.save()
        work.genres.set(terms.resolve(Genre, data.genres))
        work.developers.set(terms.resolve(Company, data.developers))
        work.series.set(terms.resolve(Series, data.series))
        work.franchises.set(terms.resolve(Franchise, data.franchises))
    release = Release(
        work=work,
        platform=_platform(data.platform_id),
        region=data.region,
        title=title if title != work.title else "",
        edition=data.edition.strip(),
        age_rating=data.age_rating.strip(),
        product_code=data.product_code.strip(),
        release_number=data.release_number,
        release_date=data.release_date,
        release_precision=data.release_precision,
        publisher=terms.resolve_one(Company, data.publisher),
    )
    stamp(release, user)
    release.save()
    if data.barcode:
        attach_barcode(release, data.barcode, user, source="manual")
    return release


def _set_texts(entry: Work | Release, data: WorkPatch | ReleasePatch) -> None:
    if data.summaries is not None:
        entry.summaries = merge_descriptions(entry.summaries, data.summaries)
    if data.remarks is not None:
        entry.remarks = merge_descriptions(entry.remarks, data.remarks)


def _set_first_release(work: Work, data: WorkPatch) -> None:
    if "first_release_date" in data.model_fields_set:
        work.first_release_date = data.first_release_date
    if data.first_release_precision is not None:
        work.first_release_precision = data.first_release_precision


@transaction.atomic
def update_release(release: Release, data: ReleasePatch) -> Release:
    fields = data.model_dump(exclude_unset=True)
    if fields.get("title") is not None:
        title = fields["title"].strip()
        release.title = "" if title == release.work.title else title
    if fields.get("platform_id"):
        release.platform = _platform(fields["platform_id"])
    _set_texts(release, data)
    for name in ("region", "release_precision", "age_rating", "product_code"):
        if fields.get(name) is not None:
            setattr(release, name, fields[name])
    if fields.get("edition") is not None:
        release.edition = terms.clean(fields["edition"])
    for name in (  # may be cleared
        "release_date",
        "release_number",
        "players_offline",
        "players_online",
    ):
        if name in fields:
            setattr(release, name, fields[name])
    if "publisher" in fields:
        release.publisher = terms.resolve_one(Company, data.publisher)
    release.save()
    if data.release_developers is not None:
        release.developers.set(terms.resolve(Company, data.release_developers))
    return release


@transaction.atomic
def update_work(work: Work, data: WorkPatch) -> Work:
    fields = data.model_dump(exclude_unset=True)
    if fields.get("title") is not None:
        title = fields["title"].strip()
        if not title:
            raise HttpError(400, _("A title is required."))
        work.title = title
    if data.media_type is not None:
        work.media_type = data.media_type
    _set_texts(work, data)
    _set_first_release(work, data)
    for name in ("game_modes", "perspectives"):
        if fields.get(name) is not None:
            setattr(work, name, _names(fields[name]))
    if data.languages is not None:
        known = {terms.clean(name): kinds for name, kinds in data.languages.items() if kinds}
        work.languages = {name: list(dict.fromkeys(kinds)) for name, kinds in known.items() if name}
    work.save()
    if data.genres is not None:
        work.genres.set(terms.resolve(Genre, data.genres))
    if data.developers is not None:
        work.developers.set(terms.resolve(Company, data.developers))
    if data.series is not None:
        work.series.set(terms.resolve(Series, data.series))
    if data.franchises is not None:
        work.franchises.set(terms.resolve(Franchise, data.franchises))
    if data.play_times is not None:
        set_play_times(work, data.play_times)
    if data.videos is not None:
        videos.set_videos(work, data.videos)
    return work


def set_play_times(work: Work, data: PlayTimesIn) -> None:
    """Play times entered by hand: kept as the game's `manual` fact, which goes before
    what any source knows. With none left there is no such fact."""
    hours = {name: value for name in NAMES if (value := getattr(data, name))}
    if not hours:
        WorkFact.objects.filter(work=work, source=MANUAL).delete()
        return
    WorkFact.objects.update_or_create(
        work=work,
        source=MANUAL,
        defaults={
            "values": hours,
            "status": WorkFact.Status.OK,
            "pinned": True,
            "fetched_at": timezone.now(),
        },
    )


def _names(values: list[str]) -> list[str]:
    """Cleaned, without blanks and repetitions, in the order given."""
    return list(dict.fromkeys(name for value in values if (name := terms.clean(value))))


@transaction.atomic
def set_barcodes(release: Release, codes: list[str], user: User) -> None:
    """The release's barcodes are exactly these: new ones are attached, missing ones go."""
    kept = [attach_barcode(release, code, user, source="manual").pk for code in codes]
    release.barcodes.exclude(pk__in=kept).delete()


def attach_barcode(release: Release, raw: str, user: User | None, *, source: str) -> Barcode:
    code = gtin.normalize_code(raw)
    if code is None:
        raise HttpError(400, _("This is not a valid barcode."))
    existing = Barcode.objects.filter(code=code).first()
    if existing is not None:
        if existing.release_id != release.pk:
            raise HttpError(409, _("This barcode already belongs to another release."))
        return existing
    barcode = Barcode(code=code, release=release, source=source, confirmed_by=user)
    stamp(barcode, user)
    barcode.save()
    return barcode


def set_work_cover(work: Work, upload: UploadedFile[bytes], max_mb: int) -> Work:
    """A general cover for the game; replaces its previous one."""
    store_image(work.cover, upload, max_mb)
    work.save(update_fields=[*COVER_FIELDS, "updated_at"])
    return work


def set_work_cover_from_url(work: Work, url: str, max_mb: int, trim: bool = True) -> Work:
    """The picture at an address somebody pasted as the game's general cover."""
    return set_work_cover(work, remote.cover_from(url, max_mb, trim), max_mb)


def remove_work_cover(work: Work) -> Work:
    if work.cover:
        work.cover.delete(save=False)
    work.save(update_fields=[*COVER_FIELDS, "updated_at"])
    return work


def set_cover(
    release: Release, upload: UploadedFile[bytes], max_mb: int, source: str = "upload"
) -> Release:
    store_image(release.cover, upload, max_mb)
    release.cover_source = source
    release.save(update_fields=[*COVER_FIELDS, "cover_source", "updated_at"])
    return release


def remove_cover(release: Release) -> Release:
    """Without a cover of its own a release shows the game's."""
    if release.cover:
        release.cover.delete(save=False)
    release.cover_source = ""
    release.save(update_fields=[*COVER_FIELDS, "cover_source", "updated_at"])
    return release


def set_cover_from_url(release: Release, url: str, max_mb: int, trim: bool = True) -> Release:
    """The picture at an address somebody pasted (a shop's photo of the box) as the cover."""
    return set_cover(release, remote.cover_from(url, max_mb, trim), max_mb, source="link")
