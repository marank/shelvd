from datetime import date

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel


class Usage(TimeStampedModel):
    """What a person asked of the assistant on one day: the count the daily limit goes by,
    and the tokens it cost the key's owner. No questions and no answers are kept."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="assistant_usage"
    )
    day: models.DateField[date, date] = models.DateField()
    questions = models.PositiveIntegerField(default=0)
    input_tokens = models.PositiveBigIntegerField(default=0)
    output_tokens = models.PositiveBigIntegerField(default=0)

    class Meta:
        ordering = ["-day"]
        verbose_name = _("assistant usage")
        verbose_name_plural = _("assistant usage")
        constraints = [
            models.UniqueConstraint(fields=["user", "day"], name="assistant_usage_per_day")
        ]

    def __str__(self) -> str:
        return f"{self.user} {self.day}: {self.questions}"
