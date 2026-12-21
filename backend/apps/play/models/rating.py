from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel

LOWEST, HIGHEST = 1, 10


class PlayRating(TimeStampedModel):
    """How much one person liked a game, from 1 to 10. Of the game, not of a release, a
    platform or a copy: every edition and region of it shares the rating, and it stays
    when the copy is sold (a remake is a game of its own in the catalog, with its own)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="play_ratings"
    )
    work = models.ForeignKey("catalog.Work", on_delete=models.CASCADE, related_name="play_ratings")
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(LOWEST), MaxValueValidator(HIGHEST)]
    )

    class Meta:
        ordering = ["work__title"]
        constraints = [
            models.UniqueConstraint(fields=["user", "work"], name="unique_user_play_rating"),
            models.CheckConstraint(
                condition=Q(rating__gte=LOWEST, rating__lte=HIGHEST), name="play_rating_1_to_10"
            ),
        ]
        verbose_name = _("rating")
        verbose_name_plural = _("ratings")

    def __str__(self) -> str:
        return f"{self.user}: {self.work} ({self.rating})"
