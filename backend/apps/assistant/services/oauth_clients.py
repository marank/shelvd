"""Which OAuth clients may ask to be let in.

A client is known by the address of its metadata document (its `client_id`), which the
OAuth library fetches. Whose documents count is an admin's decision: the hosts listed in
the integration "mcp". From such a document shelvd takes no redirect address over plain
http unless it leads to the person's own computer.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import urlsplit

from oauth2_provider.cimd import CIMDError, SafeMetadataFetcher

from apps.providers.services.integrations import config

INTEGRATION = "mcp"
FIELD = "oauth_clients"
LOOPBACK = {"localhost", "127.0.0.1", "::1"}


def allowed_hosts() -> list[str]:
    """The hosts whose clients may connect; none = nobody signs in this way."""
    raw = str(config(INTEGRATION).options.get(FIELD) or "")
    return [host.lower() for host in raw.replace(",", " ").split()]


def host_of(client_id: str) -> str:
    return (urlsplit(client_id).hostname or "").lower()


def is_loopback(address: str) -> bool:
    return (urlsplit(address).hostname or "") in LOOPBACK


class Allowed:
    """The OAuth library asks this before it fetches a client's document."""

    def has_permission(self, request: Any, client_id: str) -> bool:
        cfg = config(INTEGRATION)
        return cfg.active and host_of(client_id) in allowed_hosts()


OFFERED = ("authorization_code", "refresh_token")


def _redirects(metadata: dict[str, Any]) -> None:
    addresses = metadata.get("redirect_uris")
    for address in addresses if isinstance(addresses, list) else []:
        parts = urlsplit(str(address))
        if parts.scheme != "https" and not (parts.scheme == "http" and is_loopback(str(address))):
            raise CIMDError("redirect_uris must be https, or http to this computer only")


class Fetcher(SafeMetadataFetcher):  # type: ignore[misc]  # the library has no types
    """The library's fetcher (public addresses only, no redirects, size and time capped),
    with shelvd's rules for what a document may say."""

    def fetch(self, client_id: str) -> tuple[dict[str, Any], int]:
        metadata, max_age = super().fetch(client_id)
        _redirects(metadata)
        # Every client is a public one here (PKCE instead of a secret). One that prefers
        # signing its requests but can do without (ChatGPT says so) is taken at that.
        supported = metadata.get("token_endpoint_auth_methods_supported")
        if isinstance(supported, list) and "none" in supported:
            metadata = {**metadata, "token_endpoint_auth_method": "none"}
        # A document lists every way its client can sign in anywhere (claude.ai's names a
        # third); here it gets the code flow, so the others don't count against it.
        ways = metadata.get("grant_types")
        if isinstance(ways, list) and "authorization_code" in ways:
            metadata = {**metadata, "grant_types": [way for way in ways if way in OFFERED]}
        return metadata, int(max_age)
