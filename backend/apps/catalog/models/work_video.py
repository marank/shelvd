from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel

MANUAL = "manual"
# What YouTube's ids look like.
YOUTUBE_ID = r"^[A-Za-z0-9_-]{11}$"


class WorkVideo(TimeStampedModel):
    """A trailer or other video of a game on YouTube. Only its id and name are kept, never
    the video. `source` is who knows it: a metadata source (IGDB), whose entries follow
    what it says, or "manual" for one an admin added. A `hidden` one isn't shown and stays
    so when the source names it again."""

    work = models.ForeignKey("catalog.Work", on_delete=models.CASCADE, related_name="videos")
    youtube_id = models.CharField(max_length=20)
    name = models.CharField(max_length=200, blank=True)
    source = models.CharField(max_length=20, default=MANUAL)
    hidden = models.BooleanField(default=False)
    position = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["position", "created_at"]
        constraints = [
            models.UniqueConstraint(fields=["work", "youtube_id"], name="unique_video_per_work")
        ]
        verbose_name = _("video")
        verbose_name_plural = _("videos")

    def __str__(self) -> str:
        return f"{self.work_id} · {self.name or self.youtube_id}"
