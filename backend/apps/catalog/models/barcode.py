from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel

from .review import Created, Reviewed


class Barcode(TimeStampedModel, Reviewed, Created):
    """A GTIN printed on a box (or another code on it, e.g. a retailer's article number in
    Code 128), mapped to the release it belongs to.

    No public database maps game barcodes reliably, so every confirmed scan is stored
    here and answers the next scan of the same code without asking a provider.
    """

    # Normalized GTIN-13 (or 8/14), or an article number in upper case.
    code = models.CharField(max_length=32, unique=True)
    release = models.ForeignKey(
        "catalog.Release", on_delete=models.CASCADE, related_name="barcodes"
    )
    source = models.CharField(max_length=30, blank=True)  # "scan", "manual", "pricecharting", …

    class Meta:
        ordering = ["code"]
        verbose_name = _("barcode")
        verbose_name_plural = _("barcodes")

    def __str__(self) -> str:
        return self.code
