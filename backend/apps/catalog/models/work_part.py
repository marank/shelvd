from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import UUIDModel


class WorkPart(UUIDModel):
    """A game in a collection ("… Trilogy"), or a film in a box: each is a work of its own."""

    collection = models.ForeignKey(
        "catalog.Work", on_delete=models.CASCADE, related_name="part_links"
    )
    part = models.ForeignKey(
        "catalog.Work", on_delete=models.CASCADE, related_name="collection_links"
    )
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["position", "pk"]
        constraints = [
            models.UniqueConstraint(fields=["collection", "part"], name="unique_work_part")
        ]
        verbose_name = _("part of a collection")
        verbose_name_plural = _("parts of collections")

    def __str__(self) -> str:
        return f"{self.collection}: {self.part}"
