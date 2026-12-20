from datetime import date, datetime
from uuid import UUID

from ninja import Schema

from apps.catalog.schemas import PlatformOut

from ..models import PlayStatus


class PlayStateOut(Schema):
    id: UUID
    work_id: UUID
    platform: PlatformOut
    status: PlayStatus
    completed: bool
    finished_on: date | None
    manual: bool  # set by the person; false: noted from play time
    updated_at: datetime


class PlayStateIn(Schema):
    status: PlayStatus
    completed: bool = False
    finished_on: date | None = None
