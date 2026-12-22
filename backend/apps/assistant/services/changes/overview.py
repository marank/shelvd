"""The person's proposals: those still waiting, and what was applied lately."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from ninja.errors import HttpError

from apps.accounts.models import User

from ...models import ChangeSet, ChangeStatus
from .looks import with_looks
from .preview import check_access, preview

APPLIED_SHOWN = 20
GAMES_SHOWN = 4


@dataclass(frozen=True)
class Summary:
    id: UUID
    status: str
    library: str
    created_at: datetime
    applied_at: datetime | None
    total: int
    fields: list[str]
    games: list[dict[str, Any]]
    more_games: int
    view: str | None = None


def _allowed(user: User, change_set: ChangeSet) -> bool:
    try:
        check_access(user, change_set)
    except HttpError:
        return False
    return True


def _own(user: User, status: ChangeStatus) -> list[ChangeSet]:
    """Without those the person may no longer look at, which would only lead to an error."""
    found = ChangeSet.objects.select_related("library").filter(user=user, status=status)
    if status == ChangeStatus.OPEN:
        found = found.order_by("-created_at")
    else:
        found = found.order_by("-applied_at")[:APPLIED_SHOWN]
    return [change_set for change_set in found if _allowed(user, change_set)]


def _summary(change_set: ChangeSet) -> Summary:
    entries = preview(change_set).entries
    games: dict[str, dict[str, Any]] = {}
    for entry in entries:
        games.setdefault(entry["work_id"], entry)
    return Summary(
        id=change_set.pk,
        status=change_set.status,
        library=change_set.library.name,
        created_at=change_set.created_at,
        applied_at=change_set.applied_at,
        total=len(entries),
        fields=list(dict.fromkeys(f["name"] for entry in entries for f in entry["fields"])),
        games=with_looks(list(games.values())[:GAMES_SHOWN]),
        more_games=max(len(games) - GAMES_SHOWN, 0),
        view=change_set.view["name"] if change_set.view else None,
    )


def overview(user: User) -> list[Summary]:
    """Waiting ones first, each group with the latest on top."""
    found = [*_own(user, ChangeStatus.OPEN), *_own(user, ChangeStatus.APPLIED)]
    return [_summary(change_set) for change_set in found]


def count_open(user: User) -> int:
    return len(_own(user, ChangeStatus.OPEN))
