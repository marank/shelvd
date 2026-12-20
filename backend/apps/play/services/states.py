"""Writing play states: by the person, or noted from play time."""

from __future__ import annotations

from uuid import UUID

from django.utils.translation import gettext as _
from ninja.errors import HttpError

from apps.accounts.models import User
from apps.catalog.models import Platform, Work

from ..models import PlayState, PlayStatus
from ..schemas import PlayStateIn
from ..selectors.states import RANK


def set_state(user: User, work_id: UUID, platform_id: UUID, data: PlayStateIn) -> PlayState:
    """The person says how far they are; from then on nothing automatic changes it."""
    work = Work.objects.filter(pk=work_id).first()
    platform = Platform.objects.filter(pk=platform_id).first()
    if work is None or platform is None:
        raise HttpError(404, _("Not found."))
    finished = data.status == PlayStatus.FINISHED
    state, _created = PlayState.objects.update_or_create(
        user=user,
        work=work,
        platform=platform,
        defaults={
            "status": data.status,
            "completed": finished and data.completed,
            "finished_on": data.finished_on if finished else None,
            "manual": True,
        },
    )
    return state


def clear_state(user: User, work_id: UUID, platform_id: UUID) -> None:
    """Forget the entry: the game counts as unplayed there, and play time may note it again."""
    PlayState.objects.filter(user=user, work_id=work_id, platform_id=platform_id).delete()


def note_played(user: User, work: Work, platform: Platform) -> PlayState:
    """Somebody has play time for the game on this platform (the seam for add-ons that
    know play times): an unplayed game becomes started. An entry that exists – set by the
    person or noted before – stays as it is."""
    state, _created = PlayState.objects.get_or_create(
        user=user,
        work=work,
        platform=platform,
        defaults={"status": PlayStatus.STARTED, "manual": False},
    )
    return state


def move_states(source: Work, target: Work) -> None:
    """A game goes into another: its entries follow. Where the person has one for the
    same platform on both, the one that is further along stays."""
    kept = {(s.user_id, s.platform_id): s for s in PlayState.objects.filter(work=target)}
    for state in PlayState.objects.filter(work=source):
        existing = kept.get((state.user_id, state.platform_id))
        if existing is None:
            state.work = target
            state.save(update_fields=["work", "updated_at"])
        elif RANK[PlayStatus(state.status)] > RANK[PlayStatus(existing.status)]:
            existing.delete()
            state.work = target
            state.save(update_fields=["work", "updated_at"])
        else:
            state.delete()
