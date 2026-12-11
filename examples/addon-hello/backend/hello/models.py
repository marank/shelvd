from django.db import models

from apps.core.models import TimeStampedModel


class Greeting(TimeStampedModel):
    """One line somebody left on the sample page."""

    text = models.CharField(max_length=200)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.text
