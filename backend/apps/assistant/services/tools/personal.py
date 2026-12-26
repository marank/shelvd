"""What is the person's alone, in no library: play history, lists."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from django.db.models import Count, F, Q

from apps.play.models import PlayState, PlayStatus
from apps.play.selectors.ratings import ratings_of
from apps.sharing.models import CustomList, ListEntry

from ...schemas import MyListsInput, PlayHistoryInput
from .base import MAX_ENTRIES, Context, ToolError, elsewhere, owned_works


def play_history(ctx: Context, q: PlayHistoryInput) -> dict[str, Any]:
    states = PlayState.objects.filter(user=ctx.user).select_related("work", "platform")
    if q.play_status:
        states = states.filter(status__in=q.play_status)
    else:
        states = states.exclude(status=PlayStatus.UNPLAYED)
    if q.finished_from:
        states = states.filter(finished_on__gte=q.finished_from)
    if q.finished_until:
        states = states.filter(finished_on__lte=q.finished_until)
    owned = owned_works(ctx.libraries)
    if ctx.narrowed:
        states = states.filter(work_id__in=owned)
    states = states.order_by(F("finished_on").desc(nulls_last=True), "-updated_at")
    shown = list(states[: q.limit])
    ratings = ratings_of(ctx.user, [state.work_id for state in shown])
    return {
        "total": states.count(),
        "entries": [
            {
                "id": str(state.work_id),
                "title": state.work.title,
                "platform": state.platform.name,
                "status": state.status,
                "completed_100_percent": state.completed,
                "finished_on": state.finished_on.isoformat() if state.finished_on else None,
                "my_rating": ratings.get(state.work_id),
                "in_collection": state.work_id in owned,
            }
            for state in shown
        ],
    }


def my_lists(ctx: Context, q: MyListsInput) -> dict[str, Any]:
    lists = CustomList.objects.filter(owner=ctx.user).order_by("name")
    hidden = elsewhere(ctx, "entries__item__library") if ctx.narrowed else Q(pk__in=[])
    if q.name is None:
        counted = lists.annotate(games=Count("entries", filter=~hidden))
        return {"lists": [{"name": found.name, "count": found.games} for found in counted]}
    found = lists.filter(name__iexact=q.name.strip()).first()
    if found is None:
        names = ", ".join(f'"{name}"' for name in lists.values_list("name", flat=True))
        raise ToolError(f'No list "{q.name}". There are: {names or "none"}.')
    entries = ListEntry.objects.filter(custom_list=found).select_related(
        "release__work", "release__platform"
    )
    if ctx.narrowed:
        entries = entries.exclude(elsewhere(ctx, "item__library"))
    owned: set[UUID] = owned_works(ctx.libraries)
    return {
        "name": found.name,
        "total": entries.count(),
        "entries": [
            {
                "id": str(entry.release.work_id),
                "title": entry.release.work.title,
                "platform": entry.release.platform.name,
                "in_collection": entry.release.work_id in owned,
            }
            for entry in entries.order_by("position", "created_at")[:MAX_ENTRIES]
        ],
    }
