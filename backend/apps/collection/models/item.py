from __future__ import annotations

import secrets
from functools import cached_property
from typing import TYPE_CHECKING

from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel

from .choices import Completeness, Condition, ItemFormat, ItemStatus
from .shown_release import ShownRelease

if TYPE_CHECKING:
    from apps.play.selectors.states import Played


def item_cover_upload_to(instance: Item, filename: str) -> str:
    """A new name for every cover (see catalog.models.release.cover_upload_to)."""
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else "jpg"
    return f"item-covers/{instance.id}-{secrets.token_hex(4)}.{extension}"


class Item(TimeStampedModel):
    """One copy of a release in a library."""

    library = models.ForeignKey(
        "collection.Library", on_delete=models.CASCADE, related_name="items"
    )
    release = models.ForeignKey("catalog.Release", on_delete=models.PROTECT, related_name="items")
    format = models.CharField(
        max_length=10, choices=ItemFormat.choices, default=ItemFormat.PHYSICAL
    )
    status = models.CharField(max_length=12, choices=ItemStatus.choices, default=ItemStatus.OWNED)
    condition = models.CharField(max_length=12, choices=Condition.choices, blank=True)
    completeness = models.CharField(max_length=14, choices=Completeness.choices, blank=True)
    location = models.ForeignKey(
        "collection.Location",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="items",
    )
    # Who the copy belongs to (e.g. which family member); empty = the library owner.
    owner = models.ForeignKey(
        "collection.Person", on_delete=models.SET_NULL, null=True, blank=True, related_name="owned"
    )
    acquired_on = models.DateField(null=True, blank=True)
    purchase_price = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    # What the copy is worth today (collector's value), maintained by hand or by an import.
    current_value = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    # When that was so; set along with a new value (services.items).
    valued_on = models.DateField(null=True, blank=True)
    # What became of a sold copy; kept if it is taken back into the collection.
    sold_on = models.DateField(null=True, blank=True)
    sold_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    tags = models.ManyToManyField("collection.Tag", blank=True, related_name="items")
    # Ids in other collection tools ({"<tool>": "<id>"}), set by importers (add-ons);
    # re-imports update by them.
    external_ids = models.JSONField(default=dict, blank=True)
    notes = models.TextField(blank=True)
    # Where this copy differs from its release (empty = as the release): the library's own
    # title and cover. The shared catalog stays untouched; `shown` combines both. A box
    # that differs in more – edition, region, date – is another release: the copy moves
    # there (`release`), it doesn't pretend.
    title = models.CharField(max_length=300, blank=True)
    cover = models.ImageField(
        upload_to=item_cover_upload_to,
        blank=True,
        width_field="cover_width",
        height_field="cover_height",
    )
    cover_width = models.PositiveIntegerField(null=True, blank=True, editable=False)
    cover_height = models.PositiveIntegerField(null=True, blank=True, editable=False)
    cover_source = models.CharField(max_length=30, blank=True)  # as on a release
    # More about this copy, per language: what is special about it. What the game is about
    # its release and game say. Like notes not on public pages.
    remarks = models.JSONField(_("additional descriptions"), default=dict, blank=True)

    # What a viewer may see of the active loan ("all", or ViewerLoans); set per request.
    loan_visibility: str = "all"
    # How far the person asking is with the game on this copy's platform; set per request
    # (selectors.items.mark_played), None where nobody is asking (public pages).
    played: Played | None = None

    class Meta:
        ordering = ["release__work__title", "release__platform__name"]
        verbose_name = _("item")
        verbose_name_plural = _("items")

    def __str__(self) -> str:
        return str(self.release)

    @cached_property
    def shown(self) -> ShownRelease:
        """The release with this copy's own values: what lists, sorting and filters use."""
        return ShownRelease(self)

    @property
    def overrides(self) -> list[str]:
        """Which of the release's values this copy replaces."""
        present = {
            "title": bool(self.title),
            "cover": bool(self.cover),
        }
        return [name for name, on in present.items() if on]

    @property
    def display_title(self) -> str:
        return self.title or self.release.display_title

    @property
    def title_to_sort(self) -> str:
        """The title shown – or what the game is to be sorted as, unless the copy or its
        release has a title of its own."""
        return self.title or self.release.title_to_sort

    @property
    def cover_aspect(self) -> float | None:
        if self.cover and self.cover_width and self.cover_height:
            return round(self.cover_width / self.cover_height, 4)
        return self.release.cover_aspect

    @property
    def cover_url(self) -> str | None:
        if self.cover:
            return self.cover.url
        return self.release.cover_url
