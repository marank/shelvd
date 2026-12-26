from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel


class Draft(TimeStampedModel):
    """A game somebody collected while adding, but hasn't saved yet: a new arrival. Theirs
    alone, on every device; saving or removing it deletes the entry."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="drafts"
    )
    # Where it is meant to go; empty for somebody without a library (onto the wishlist).
    library = models.ForeignKey(
        "collection.Library", on_delete=models.CASCADE, null=True, blank=True, related_name="drafts"
    )
    # The frontend's name for it, so that sending it again changes it instead of adding one.
    key = models.CharField(max_length=64)
    # The game with its barcode and details, as the frontend keeps it (useAddRound: Draft).
    payload = models.JSONField()

    class Meta:
        ordering = ["-created_at", "-key"]
        constraints = [
            models.UniqueConstraint(fields=["user", "key"], name="unique_user_draft_key")
        ]
        verbose_name = _("new arrival")
        verbose_name_plural = _("new arrivals")

    def __str__(self) -> str:
        return f"{self.user}: {self.key}"
