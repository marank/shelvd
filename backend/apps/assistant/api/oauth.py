"""What an OAuth client reads and calls itself: the two metadata documents and the token
endpoint. No session and no CSRF – the OAuth library's own views, closed (404) until an
admin lets clients sign in. Their addresses are in `urls.py`."""

from collections.abc import Callable
from functools import wraps
from typing import Any

from django.http import HttpRequest, HttpResponse, HttpResponseNotFound, JsonResponse
from oauth2_provider.views import (
    OAuthProtectedResourceMetadataView,
    OAuthServerMetadataView,
    RevokeTokenView,
    TokenView,
)

from ..services import oauth

View = Callable[..., HttpResponse]


def opened(view: View) -> View:
    """The view, once clients may sign in."""

    @wraps(view)
    def gate(request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        if not oauth.enabled():
            return JsonResponse({"detail": "Not found."}, status=404)
        return view(request, *args, **kwargs)

    # The library's views take no CSRF token (a client has no session); keep that mark.
    gate.csrf_exempt = getattr(view, "csrf_exempt", False)  # type: ignore[attr-defined]
    return gate


class ResourceMetadata(OAuthProtectedResourceMetadataView):  # type: ignore[misc]
    """There is one protected resource, the MCP endpoint, wherever the document is read."""

    def get_resource(self, request: HttpRequest) -> str:
        return oauth.resource(request)


server_metadata = opened(OAuthServerMetadataView.as_view())
resource_metadata = opened(ResourceMetadata.as_view())
token = opened(TokenView.as_view())
revoke = opened(RevokeTokenView.as_view())


def authorize(request: HttpRequest) -> HttpResponse:
    """The page that asks the person is the app's (`/oauth/authorize`, served by nginx or
    Vite): this only gives the address a name for the metadata document."""
    return HttpResponseNotFound()
