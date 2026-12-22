"""Signing an AI client in (OAuth): what a client asks for, the person's answer, and whose
collection a client's token opens.

django-oauth-toolkit does the protocol – checking the request, codes, tokens, refreshing.
shelvd asks the person on a page of its own (`/oauth/authorize` in the app, fed by
`api/connections.py`) and remembers the answer as a `Connection` with the libraries picked.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from uuid import UUID

from django.conf import settings
from django.db import transaction
from django.http import HttpRequest
from django.utils import timezone
from django.utils.translation import gettext as _
from ninja.errors import HttpError
from oauth2_provider.exceptions import FatalClientError, OAuthToolkitError
from oauth2_provider.models import (
    clear_expired as clear_expired_tokens,
)
from oauth2_provider.models import (
    get_access_token_model,
    get_application_model,
    get_grant_model,
    get_refresh_token_model,
)
from oauth2_provider.oauth2_backends import get_oauthlib_core
from oauth2_provider.settings import oauth2_settings
from oauthlib.oauth2.rfc6749.errors import CustomOAuth2Error

from apps.accounts.models import User

from ..models import Connection
from . import oauth_clients, tokens

SCOPE: str = settings.OAUTH_SCOPE
MCP_PATH = "/api/mcp"


def enabled() -> bool:
    """Clients may sign in: the MCP endpoint is open and an admin allows some."""
    return tokens.enabled() and bool(oauth_clients.allowed_hosts())


def resource(request: HttpRequest) -> str:
    """What a token is for: the MCP endpoint, as the client sees its address."""
    return request.build_absolute_uri(MCP_PATH)


def usable(application: Any) -> bool:
    """A client an admin entered by hand, or one from a host that is still allowed."""
    if application.registration_source != application.RegistrationSource.CIMD:
        return True
    return oauth_clients.host_of(application.client_id) in oauth_clients.allowed_hosts()


class SendBack(Exception):  # noqa: N818 – not an error of ours: the client gets its answer
    """The request can't be granted, and the client is to hear why: go to `url`."""

    def __init__(self, url: str) -> None:
        super().__init__(url)
        self.url = url


def _with_issuer(request: HttpRequest, url: str) -> str:
    """Answers to a client say who they are from (RFC 9207), errors too."""
    parts = urlsplit(url)
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k != "iss"]
    query.append(("iss", oauth2_settings.oauth2_authorization_server_issuer(request)))
    return urlunsplit(parts._replace(query=urlencode(query)))


def _refusal(request: HttpRequest, error: OAuthToolkitError) -> Exception:
    """Bad client or redirect address: tell the person, never send them there. Anything
    else goes back to the client as an OAuth error."""
    problem = error.oauthlib_error
    if isinstance(error, FatalClientError) or not problem.redirect_uri:
        return HttpError(
            400,
            _("This app can't be connected: %(reason)s")
            % {"reason": problem.description or problem.error},
        )
    separator = "&" if "?" in problem.redirect_uri else "?"
    return SendBack(_with_issuer(request, problem.redirect_uri + separator + problem.urlencoded))


def _problem(
    request: HttpRequest, credentials: dict[str, Any], code: str, description: str
) -> Exception:
    """A rule of shelvd's own that the request breaks, put like the library's errors."""
    error = CustomOAuth2Error(error=code, description=description, state=credentials.get("state"))
    return _refusal(
        request, OAuthToolkitError(error=error, redirect_uri=credentials["redirect_uri"])
    )


@dataclass
class Asking:
    """A client's request to be let in, checked."""

    application: Any  # the OAuth library's Application
    scopes: list[str]
    credentials: dict[str, Any]

    @property
    def redirect(self) -> str:
        return str(self.credentials["redirect_uri"])


def _for_us(request: HttpRequest, wanted: list[str]) -> bool:
    """Tokens are for the MCP endpoint only (RFC 8707); a client may name it or the app."""
    ours = resource(request)
    return all(ours == r or ours.startswith(r.rstrip("/") + "/") for r in wanted)


def asking(request: HttpRequest) -> Asking:
    """The request in the page's address (`request.GET`), or why it can't be granted:
    an HttpError for the person, `SendBack` for the client."""
    if not enabled():
        raise HttpError(404, _("Not found."))
    try:
        scopes, credentials = get_oauthlib_core().validate_authorization_request(request)
    except OAuthToolkitError as error:
        raise _refusal(request, error) from error
    application = get_application_model().objects.get(client_id=credentials["client_id"])
    if not usable(application):
        raise HttpError(400, _("This app isn't allowed to connect."))
    wanted = request.GET.getlist("resource")
    if not _for_us(request, wanted):
        raise _problem(
            request,
            credentials,
            "invalid_target",
            "Tokens are only given out for this server's MCP endpoint.",
        )
    # The library refuses a plain challenge too, but only once the person has said yes.
    if credentials.get("code_challenge_method") != "S256":
        raise _problem(request, credentials, "invalid_request", "PKCE with S256 is required.")
    if wanted:
        credentials["resource"] = wanted
    return Asking(application, list(scopes), credentials)


@transaction.atomic
def answer(request: HttpRequest, user: User, allow: bool, library_ids: list[UUID]) -> str:
    """Where the person's browser goes next: back to the client, with a code that it
    trades for tokens, or with the news that the person said no."""
    asked = asking(request)
    libraries = tokens.chosen_libraries(user, library_ids) if allow else []
    try:
        url, _headers, _body, _status = get_oauthlib_core().create_authorization_response(
            request, asked.scopes, asked.credentials, allow
        )
    except OAuthToolkitError as error:
        refusal = _refusal(request, error)
        if isinstance(refusal, SendBack):
            return refusal.url
        raise refusal from error
    connection, _created = Connection.objects.get_or_create(
        user=user, application=asked.application
    )
    connection.libraries.set(libraries)
    return str(url)


def authenticate(request: HttpRequest) -> Connection | None:
    """The connection a request's bearer token belongs to: a token this server gave out
    for this endpoint, not expired, of a person who may still sign in and a client that
    is still let in."""
    valid, checked = get_oauthlib_core().verify_request(request, scopes=[SCOPE])
    if not valid:
        return None
    token = checked.access_token
    if token.user is None or not token.user.is_active or not usable(token.application):
        return None
    connection = (
        Connection.objects.select_related("user", "application")
        .filter(user=token.user, application=token.application)
        .first()
    )
    if connection is None:
        return None
    now = timezone.now()
    if connection.last_used_at is None or now - connection.last_used_at > timedelta(minutes=1):
        Connection.objects.filter(pk=connection.pk).update(last_used_at=now)
    return connection


@transaction.atomic
def disconnect(connection: Connection) -> None:
    """The client is out: its tokens and codes are gone with the connection."""
    theirs = {"user": connection.user, "application": connection.application}
    get_refresh_token_model().objects.filter(**theirs).delete()
    get_access_token_model().objects.filter(**theirs).delete()
    get_grant_model().objects.filter(**theirs).delete()
    connection.delete()


_cleared: list[datetime] = []


def clear_expired() -> dict[str, int]:
    """Once a day: codes and tokens that have run out leave the database (a job of the
    scheduler, see `apps.py`)."""
    now = timezone.now()
    if _cleared and now - _cleared[-1] < timedelta(days=1):
        return {}
    _cleared[:] = [now]
    clear_expired_tokens()
    return {}
