"""Deleting a game or release – only while nobody has anything tied to it."""

from __future__ import annotations

from collections import Counter

from django.db import transaction
from django.db.models import ForeignObjectRel, Model, QuerySet
from django.utils.translation import gettext as _
from ninja.errors import HttpError

from apps.core.services.files import delete_files_on_commit

from ..models import Release, Work
from ..schemas import UsesOut

# What people keep, by model; anything else outside the catalog (an add-on's) is "others".
KINDS = {
    "collection.item": "copies",
    "tracking.wishlistentry": "wishes",
    "sharing.listentry": "list_entries",
    "play.playstate": "plays",
    "play.workrating": "plays",
}


def _tied(entries: QuerySet[Release] | QuerySet[Work]) -> Counter[str]:
    """Rows outside the catalog that point at these entries."""
    found: Counter[str] = Counter()
    for relation in entries.model._meta.get_fields(include_hidden=True):
        if not isinstance(relation, ForeignObjectRel):
            continue
        model: type[Model] = relation.related_model
        if model._meta.app_label != "catalog":
            rows = model._default_manager.filter(**{f"{relation.field.name}__in": entries})
            found[KINDS.get(model._meta.label_lower, "others")] += rows.count()
    return found


def _uses(found: Counter[str]) -> UsesOut:
    return UsesOut.model_validate(dict(found))


def release_uses(release: Release) -> UsesOut:
    last = not release.work.releases.exclude(pk=release.pk).exists()
    uses = _uses(_tied(Release.objects.filter(pk=release.pk)))
    uses.last_release = last
    return uses


def work_uses(work: Work) -> UsesOut:
    return _uses(_tied(Work.objects.filter(pk=work.pk)) + _tied(work.releases.all()))


def _require_unused(uses: UsesOut) -> None:
    if uses.last_release:
        raise HttpError(409, _("A game's only release can't be deleted. Delete the game instead."))
    if uses.used:
        raise HttpError(409, _("It can't be deleted: copies or people's entries depend on it."))


@transaction.atomic
def delete_release(release: Release) -> None:
    _require_unused(release_uses(release))
    delete_files_on_commit([release.cover])
    release.delete()


@transaction.atomic
def delete_work(work: Work) -> None:
    _require_unused(work_uses(work))
    delete_files_on_commit([work.cover, *(release.cover for release in work.releases.all())])
    work.delete()
