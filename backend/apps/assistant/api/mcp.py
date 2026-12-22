"""The MCP endpoint (`POST /api/mcp`): what outside AI clients talk to.

No session, no cookies: a personal access token in the `Authorization` header, or the
token of a client the person let in by signing in (OAuth, `services/oauth.py`), so there
is nothing for CSRF to protect – but a browser page that isn't ours is turned away by its
Origin. Closed (404) until an admin switches the integration on.
"""

from __future__ import annotations

import json

from django.conf import settings
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.urls import reverse
from django.utils.translation import gettext as _
from ninja import Router

from ..models import AccessToken, Connection
from ..services import mcp, oauth, tokens
from ..services.tools import Context

router = Router(tags=["assistant"], auth=None)

MAX_BODY = 64 * 1024


def _unauthorized(request: HttpRequest) -> HttpResponse:
    """No way in – and, where clients may sign in, where one learns how (RFC 9728)."""
    response = JsonResponse({"detail": _("A valid access token is needed.")}, status=401)
    challenge = 'Bearer realm="shelvd"'
    if oauth.enabled():
        document = request.build_absolute_uri(
            reverse("oauth2_provider:oauth-resource-metadata-path")
        )
        challenge += f', resource_metadata="{document}", scope="{oauth.SCOPE}"'
    response["WWW-Authenticate"] = challenge
    return response


def _access(request: HttpRequest) -> AccessToken | Connection | None:
    """Whose request this is: a personal token's, or a client's that signed in."""
    scheme, _sep, secret = request.headers.get("Authorization", "").partition(" ")
    if scheme.lower() != "bearer":
        return None
    if secret.strip().startswith(tokens.PREFIX):
        return tokens.authenticate(secret.strip())
    return oauth.authenticate(request) if oauth.enabled() else None


def _context(request: HttpRequest) -> Context | None:
    access = _access(request)
    if access is None:
        return None
    return Context(
        user=access.user,
        libraries=list(tokens.readable_libraries(access)),
        narrowed=access.libraries.exists(),
        base_url=request.build_absolute_uri("/").rstrip("/"),
    )


def _reply(reply: mcp.Reply) -> HttpResponse:
    if reply.body is None:
        return HttpResponse(status=reply.status)
    return JsonResponse(reply.body, status=reply.status)


@router.api_operation(["GET", "POST", "DELETE"], "", include_in_schema=False)
def endpoint(request: HttpRequest) -> HttpResponse:
    if not tokens.enabled():
        return JsonResponse({"detail": _("Not found.")}, status=404)
    origin = request.headers.get("Origin")
    if origin is not None and origin not in settings.CSRF_TRUSTED_ORIGINS:
        return JsonResponse({"detail": _("This origin is not allowed.")}, status=403)
    ctx = _context(request)
    if ctx is None:
        return _unauthorized(request)
    if request.method != "POST":
        # No stream to listen on and no session to end.
        response = HttpResponse(status=405)
        response["Allow"] = "POST"
        return response
    if len(request.body) > MAX_BODY:
        return HttpResponse(status=413)
    try:
        message = json.loads(request.body)
    except ValueError:
        return _reply(mcp.error(None, mcp.RpcError(mcp.PARSE_ERROR, "Parse error")))
    headers = {name.lower(): value for name, value in request.headers.items()}
    return _reply(mcp.handle(message, headers, ctx))
