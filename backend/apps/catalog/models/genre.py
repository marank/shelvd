from django.db import models
from django.db.models.functions import Lower
from django.utils.translation import gettext_lazy as _

from apps.core.services.language import reader_language

from .term import CatalogTerm


class Genre(CatalogTerm):
    name = models.CharField(max_length=100, unique=True)
    # Names per language ({"de": "Rollenspiel"}): `name` is shown where the reader's has none.
    names = models.JSONField(_("names"), default=dict, blank=True)
    # Other spellings that mean it ("RPG"): sources and people find it by them.
    aliases = models.JSONField(_("also known as"), default=list, blank=True)
    external_ids = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(Lower("name"), name="genre_name_unique_ci")]
        verbose_name = _("genre")
        verbose_name_plural = _("genres")

    def __str__(self) -> str:
        return self.name

    @property
    def label(self) -> str:
        return str(self.names.get(reader_language().split("-")[0]) or self.name)

    @property
    def spellings(self) -> list[str]:
        """Every name it goes by."""
        return [self.name, *self.names.values(), *self.aliases]
