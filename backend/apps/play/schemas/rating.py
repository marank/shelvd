from uuid import UUID

from ninja import Schema
from pydantic import Field

from ..models.rating import HIGHEST, LOWEST


class PlayRatingOut(Schema):
    work_id: UUID
    # 1–10; null: not rated.
    rating: int | None


class PlayRatingIn(Schema):
    rating: int = Field(ge=LOWEST, le=HIGHEST)
