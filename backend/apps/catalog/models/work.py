import secrets
from datetime import date
from typing import TYPE_CHECKING, Any

from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel
from apps.core.services.language import description_for

from .choices import DatePrecision, MediaType, WorkVariant
from .dates import period, sort_date
from .review import Created, Reviewed

if TYPE_CHECKING:
    from django.db.models.fields.related_descriptors import RelatedManager

    from .release import Release
    from .work_fact import WorkFact
    from .work_part import WorkPart
    from .work_video import WorkVideo


def work_cover_upload_to(instance: Work, filename: str) -> str:
    """A new name for every cover, so a replaced one gets a new (uncached) URL."""
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else "jpg"
    return f"covers/works/{instance.id}-{secrets.token_hex(4)}.{extension}"


class Work(TimeStampedModel, Reviewed, Created):
    """The game (or film) itself, independent of platform and region."""

    title = models.CharField(max_length=300)
    # What it is sorted as, where the title misleads ("Final Fantasy 07"); empty = the title.
    sort_title = models.CharField(max_length=300, blank=True)
    media_type = models.CharField(max_length=10, choices=MediaType.choices, default=MediaType.GAME)
    # A remake, remaster, expansion – and of which game; a collection has `part_links`.
    variant = models.CharField(max_length=12, choices=WorkVariant.choices, blank=True)
    based_on = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True, related_name="versions"
    )
    # Somebody said so themselves: a source doesn't change it any more.
    relations_by_hand = models.BooleanField(default=False, editable=False)
    # What it is about, per language: {"de": …, "en": …}. Its releases and
    # copies show it in every language they have no text of their own in.
    summaries = models.JSONField(_("descriptions"), default=dict, blank=True)
    # More about the game alone, per language: nothing below shows it.
    remarks = models.JSONField(_("additional descriptions"), default=dict, blank=True)
    # "The Legend of Zelda"; several for crossovers ("Mario", "Mario Kart").
    series = models.ManyToManyField("catalog.Series", blank=True, related_name="works")
    franchises = models.ManyToManyField("catalog.Franchise", blank=True, related_name="works")
    # First released anywhere: the first day of the period, as on a release ("Q1 2027" →
    # 2027-01-01). No date with "day": unknown; with "tba": announced without one.
    first_release_date = models.DateField(null=True, blank=True)
    first_release_precision = models.CharField(
        max_length=10, choices=DatePrecision.choices, default=DatePrecision.DAY
    )
    # How it's played, as keys (catalog.vocabulary): "single_player", "coop" …
    game_modes = models.JSONField(default=list, blank=True)
    perspectives = models.JSONField(default=list, blank=True)  # "third_person" …
    # Language → what it covers: {"de": ["audio", "subtitles", "interface"]}.
    languages = models.JSONField(default=dict, blank=True)
    genres = models.ManyToManyField("catalog.Genre", blank=True, related_name="works")
    developers = models.ManyToManyField("catalog.Company", blank=True, related_name="developed")
    external_ids = models.JSONField(default=dict, blank=True)
    # A general cover for the game (key art), optional: shown for the game and for its
    # releases that have no cover of their own.
    cover = models.ImageField(
        upload_to=work_cover_upload_to,
        blank=True,
        width_field="cover_width",
        height_field="cover_height",
    )
    cover_width = models.PositiveIntegerField(null=True, blank=True, editable=False)
    cover_height = models.PositiveIntegerField(null=True, blank=True, editable=False)
    cover_source = models.CharField(max_length=30, blank=True)  # as on a release
    # Without a cover of its own: the release whose cover stands for the game. Empty = the
    # first one that has a cover.
    cover_release = models.ForeignKey(
        "catalog.Release", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )

    if TYPE_CHECKING:
        facts: RelatedManager[WorkFact]
        collection_links: RelatedManager[WorkPart]
        part_links: RelatedManager[WorkPart]
        releases: RelatedManager[Release]
        versions: RelatedManager[Work]
        videos: RelatedManager[WorkVideo]

    class Meta:
        ordering = ["title"]
        verbose_name = _("work")
        verbose_name_plural = _("works")

    def __str__(self) -> str:
        return self.title

    def save(self, *args: Any, **kwargs: Any) -> None:
        self.first_release_date, _ = period(self.first_release_precision, self.first_release_date)
        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = {*kwargs["update_fields"], "first_release_date"}
        super().save(*args, **kwargs)

    @property
    def first_sort_date(self) -> date:
        """The end of the first release's period (far future if unknown), as a release's."""
        return sort_date(self.first_release_precision, self.first_release_date)

    @property
    def summary(self) -> str:
        """What it is about, in the reader's language if there, else in another."""
        return description_for(self.summaries)[0]

    @property
    def summary_language(self) -> str:
        return description_for(self.summaries)[1]

    @property
    def own_cover_aspect(self) -> float | None:
        if self.cover and self.cover_width and self.cover_height:
            return round(self.cover_width / self.cover_height, 4)
        return None

    def shown_cover(self) -> tuple[str | None, float | None]:
        """The game's cover: its own, else the chosen release's, else the first release
        cover (needs releases prefetched)."""
        if self.cover:
            return self.cover.url, self.own_cover_aspect
        covered = sorted(
            (r for r in self.releases.all() if r.cover),
            key=lambda r: (r.pk != self.cover_release_id, r.sort_date, r.pk),
        )
        return (covered[0].cover.url, covered[0].cover_aspect) if covered else (None, None)
