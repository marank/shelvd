"""Personal access tokens for AI clients: made, checked, and what they may read."""

from __future__ import annotations

import hashlib
import secrets
from datetime import timedelta
from uuid import UUID

from django.db.models import QuerySet
from django.utils import timezone
from django.utils.translation import gettext as _
from ninja.errors import HttpError

from apps.accounts.models import User
from apps.collection.models import Library
from apps.collection.services.access import visible_libraries
from apps.providers.services.integrations import config

from ..models import AccessToken, Connection

PREFIX = "shelvd_"
INTEGRATION = "mcp"
MAX_TOKENS = 20


def enabled() -> bool:
    """Whether an admin has opened the MCP endpoint (off by default)."""
    return config(INTEGRATION).active


def _hash(secret: str) -> str:
    return hashlib.sha256(secret.encode()).hexdigest()


def create_token(user: User, name: str, library_ids: list[UUID]) -> tuple[AccessToken, str]:
    """A new token and its secret – the only time the secret exists in clear text."""
    name = name.strip()
    if not name:
        raise HttpError(400, _("Give the token a name."))
    if user.access_tokens.count() >= MAX_TOKENS:
        raise HttpError(400, _("Too many access tokens: remove one first."))
    libraries = chosen_libraries(user, library_ids)
    secret = PREFIX + secrets.token_urlsafe(32)
    token = AccessToken.objects.create(
        user=user, name=name[:100], token_hash=_hash(secret), hint=secret[-4:]
    )
    token.libraries.set(libraries)
    return token, secret


def authenticate(secret: str) -> AccessToken | None:
    """The token with this secret, if it exists and its owner may still sign in."""
    if not secret.startswith(PREFIX):
        return None
    token = AccessToken.objects.select_related("user").filter(token_hash=_hash(secret)).first()
    if token is None or not token.user.is_active:
        return None
    now = timezone.now()
    if token.last_used_at is None or now - token.last_used_at > timedelta(minutes=1):
        AccessToken.objects.filter(pk=token.pk).update(last_used_at=now)
    return token


def readable_libraries(access: AccessToken | Connection) -> QuerySet[Library]:
    """What a token or a connected client may read: its libraries – all of the person's if
    it names none – as far as the person can still see them."""
    libraries = visible_libraries(access.user)
    chosen = access.libraries.values("pk")
    if chosen.exists():
        libraries = libraries.filter(pk__in=chosen)
    return libraries.order_by("name")


def chosen_libraries(user: User, library_ids: list[UUID]) -> list[Library]:
    """The libraries somebody picked, all of which they must be able to see."""
    libraries = list(visible_libraries(user).filter(pk__in=library_ids))
    if len(libraries) != len(set(library_ids)):
        raise HttpError(400, _("Library not found."))
    return libraries
