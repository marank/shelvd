from typing import Any

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel


class ChangeStatus(models.TextChoices):
    OPEN = "open"
    APPLIED = "applied"
    DISCARDED = "discarded"


class ChangeSet(TimeStampedModel):
    """Changes to games, releases and copies – and a saved view to add – an AI model
    proposed on a person's behalf. Nothing is changed until that person, signed in to
    shelvd, applies them."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="change_sets"
    )
    library = models.ForeignKey(
        "collection.Library", on_delete=models.CASCADE, related_name="change_sets"
    )
    status = models.CharField(
        max_length=10, choices=ChangeStatus.choices, default=ChangeStatus.OPEN
    )
    # What to do, per entry (services.changes.entries.Entry); compared with what is there
    # each time it is shown, so a preview never tells old news.
    entries: models.JSONField[Any, Any] = models.JSONField(default=list)
    # A saved view to add for the person (services.changes.views), or none.
    view: models.JSONField[Any, Any] = models.JSONField(null=True, blank=True)
    # What was changed, as it was shown when it was applied.
    applied: models.JSONField[Any, Any] = models.JSONField(default=list, blank=True)
    applied_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = _("proposed changes")
        verbose_name_plural = _("proposed changes")

    def __str__(self) -> str:
        return f"{self.user} {self.created_at:%Y-%m-%d}: {self.status}"
