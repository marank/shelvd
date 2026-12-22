"""Addresses an OAuth client uses, outside the API's router: the metadata documents have
to lie at the server's root (RFC 8414, RFC 9728), and the OAuth library finds its own
endpoints by these names in the namespace `oauth2_provider`."""

from django.urls import path

from .api import oauth

app_name = "oauth2_provider"

urlpatterns = [
    path(
        ".well-known/oauth-authorization-server",
        oauth.server_metadata,
        name="oauth-server-metadata",
    ),
    path(
        ".well-known/oauth-protected-resource",
        oauth.resource_metadata,
        name="oauth-resource-metadata",
    ),
    # … and where a client looks first for a resource with a path.
    path(
        ".well-known/oauth-protected-resource/api/mcp",
        oauth.resource_metadata,
        name="oauth-resource-metadata-path",
    ),
    path("api/oauth/token", oauth.token, name="token"),
    path("api/oauth/revoke", oauth.revoke, name="revoke-token"),
    path("oauth/authorize", oauth.authorize, name="authorize"),
]
