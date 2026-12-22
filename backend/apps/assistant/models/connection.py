from urllib.parse import urlsplit

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel


class Connection(TimeStampedModel):
    """An AI client a person let in by signing in (OAuth) instead of pasting a token: who,
    which client, and the libraries it may read. The client's tokens are the OAuth
    library's; without this entry none of them opens anything."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="connections"
    )
    application = models.ForeignKey(
        "oauth2_provider.Application", on_delete=models.CASCADE, related_name="+"
    )
    # The libraries it may read; none = every library the person can see.
    libraries = models.ManyToManyField("collection.Library", blank=True, related_name="connections")
    last_used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "application"], name="one_connection_per_client"
            )
        ]
        verbose_name = _("connection")
        verbose_name_plural = _("connections")

    def __str__(self) -> str:
        return f"{self.user}: {self.application}"

    @property
    def host(self) -> str:
        """Where the client's document lies: the part of it nobody else can claim."""
        return (urlsplit(str(self.application.client_id)).hostname or "").lower()

    @property
    def name(self) -> str:
        return str(self.application.name or self.host)
