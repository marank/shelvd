from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel


class PlayStatus(models.TextChoices):
    UNPLAYED = "unplayed"
    STARTED = "started"
    PAUSED = "paused"  # set aside, to be picked up again
    FINISHED = "finished"
    DROPPED = "dropped"  # won't be picked up again


class PlayState(TimeStampedModel):
    """How far one person is with a game on one platform. No entry means unplayed. It
    belongs to the person, not to a copy or a library: it stays when the copy is sold and
    exists for games they never owned."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="play_states"
    )
    work = models.ForeignKey("catalog.Work", on_delete=models.CASCADE, related_name="play_states")
    platform = models.ForeignKey(
        "catalog.Platform", on_delete=models.CASCADE, related_name="play_states"
    )
    status = models.CharField(max_length=10, choices=PlayStatus.choices, default=PlayStatus.STARTED)
    # 100 %: only said of a finished game.
    completed = models.BooleanField(default=False)
    finished_on = models.DateField(null=True, blank=True)
    # Set by the person. An entry noted from play time (services.states.note_played) is
    # not, and nothing automatic ever changes one that is.
    manual = models.BooleanField(default=True)

    class Meta:
        ordering = ["work__title", "platform__name"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "work", "platform"], name="unique_user_play_state"
            )
        ]
        verbose_name = _("play state")
        verbose_name_plural = _("play states")

    def __str__(self) -> str:
        return f"{self.user}: {self.work} / {self.platform} ({self.status})"
