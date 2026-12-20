from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

from apps.core.models import TimeStampedModel


class AccessToken(TimeStampedModel):
    """Lets an AI client read a person's collection through the MCP endpoint, as that
    person and never more. Only a hash of the token is kept: it is shown once, when made."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="access_tokens"
    )
    name = models.CharField(max_length=100)  # where it is used: "Claude on my laptop"
    token_hash = models.CharField(max_length=64, unique=True, editable=False)
    hint = models.CharField(max_length=8, editable=False)  # its last characters, to tell them apart
    # The libraries it may read; none = every library the person can see.
    libraries = models.ManyToManyField(
        "collection.Library", blank=True, related_name="access_tokens"
    )
    last_used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["created_at"]
        verbose_name = _("access token")
        verbose_name_plural = _("access tokens")

    def __str__(self) -> str:
        return f"{self.user}: {self.name}"
