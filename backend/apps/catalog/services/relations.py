"""How games relate: what a remake or remaster is based on, what a collection contains."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from uuid import UUID

from django.db.models import Q
from django.utils.translation import gettext as _
from ninja.errors import HttpError

from ..models import Work, WorkPart, WorkVariant


def _leads_back(start: Iterable[UUID], to: UUID, step: Callable[[set[UUID]], set[UUID]]) -> bool:
    """Whether following `step` from these games comes to `to`."""
    seen: set[UUID] = set()
    here = set(start)
    while here:
        if to in here:
            return True
        seen |= here
        here = step(here) - seen
    return False


def _bases(works: set[UUID]) -> set[UUID]:
    found = Work.objects.filter(pk__in=works).exclude(based_on=None)
    return set(found.values_list("based_on_id", flat=True))


def _parts(works: set[UUID]) -> set[UUID]:
    return set(WorkPart.objects.filter(collection_id__in=works).values_list("part_id", flat=True))


def set_based_on(work: Work, base_id: UUID | None) -> None:
    """The game it is a new version of (not saved here); never itself, not even in a circle."""
    if base_id is None:
        work.based_on = None
        return
    base = Work.objects.filter(pk=base_id).first()
    if base is None:
        raise HttpError(400, _("Unknown work."))
    if _leads_back([base.pk], work.pk, _bases):
        raise HttpError(400, _("A game can't be based on itself."))
    work.based_on = base


def set_parts(work: Work, part_ids: Sequence[UUID]) -> None:
    """The games a collection contains, in this order."""
    wanted = list(dict.fromkeys(part_ids))
    if Work.objects.filter(pk__in=wanted).count() != len(wanted):
        raise HttpError(400, _("Unknown work."))
    if _leads_back(wanted, work.pk, _parts):
        raise HttpError(400, _("A collection can't contain itself."))
    WorkPart.objects.filter(collection=work).exclude(part_id__in=wanted).delete()
    for position, part_id in enumerate(wanted):
        WorkPart.objects.update_or_create(
            collection=work, part_id=part_id, defaults={"position": position}
        )


def from_source(
    work: Work, variant: str, based_on: Work | None, collections: Iterable[Work]
) -> None:
    """What a source says about it, as far as its other games are in the catalog. Only adds,
    and nothing where somebody said it themselves."""
    if not work.relations_by_hand and variant:
        new = based_on
        if new is not None and _leads_back([new.pk], work.pk, _bases):
            new = None
        before = (work.variant, work.based_on_id)
        work.variant = work.variant or variant
        if work.based_on_id is None and work.variant != WorkVariant.COLLECTION:
            work.based_on = new
        if before != (work.variant, work.based_on_id):
            work.save(update_fields=["variant", "based_on", "updated_at"])
    for collection in collections:
        if collection.relations_by_hand or _leads_back([work.pk], collection.pk, _parts):
            continue
        WorkPart.objects.get_or_create(collection=collection, part=work)


def take_over(source: Work, target: Work) -> None:
    """Before `source` goes: what was tied to it is tied to `target`, where that makes sense."""
    Work.objects.filter(based_on=source).exclude(pk=target.pk).update(based_on=target)
    if target.based_on_id == source.pk:
        target.based_on = None
    elif target.based_on_id is None and source.based_on_id not in (None, target.pk):
        target.based_on_id = source.based_on_id
    target.variant = target.variant or source.variant
    target.save(update_fields=["based_on", "variant", "updated_at"])
    links = WorkPart.objects.filter(Q(collection=source) | Q(part=source))
    for link in links:
        collection_id = target.pk if link.collection_id == source.pk else link.collection_id
        part_id = target.pk if link.part_id == source.pk else link.part_id
        if collection_id == part_id or _leads_back([part_id], collection_id, _parts):
            continue
        WorkPart.objects.get_or_create(
            collection_id=collection_id, part_id=part_id, defaults={"position": link.position}
        )
