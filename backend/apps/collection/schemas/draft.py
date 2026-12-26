from typing import Any
from uuid import UUID

from ninja import Schema


class DraftOut(Schema):
    key: str
    payload: dict[str, Any]


class DraftIn(Schema):
    library_id: UUID | None = None
    payload: dict[str, Any]
