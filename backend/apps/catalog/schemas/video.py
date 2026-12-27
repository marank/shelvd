from uuid import UUID

from ninja import Field, Schema

from ..models.work_video import YOUTUBE_ID


class VideoOut(Schema):
    """A trailer or other video on YouTube; its still comes from
    `/catalog/videos/<id>/image`."""

    id: UUID
    youtube_id: str
    name: str
    source: str  # igdb … | manual
    hidden: bool  # only the editor shows it


class VideoIn(Schema):
    youtube_id: str = Field(pattern=YOUTUBE_ID)
    name: str = Field("", max_length=200)
    hidden: bool = False
