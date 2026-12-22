"""Signing an AI client in: discovery, the person's answer, tokens, and what they open.

The client's metadata document is never fetched here: `document` stands in for the web."""

import base64
import hashlib
import json
from typing import Any
from urllib.parse import parse_qs, urlencode, urlsplit

import pytest
from django.test import Client
from oauth2_provider.cimd import CIMDError, SafeMetadataFetcher
from oauth2_provider.models import get_access_token_model, get_refresh_token_model

from apps.accounts.models import User
from apps.assistant.models import Connection
from apps.assistant.services import oauth_clients, tokens
from apps.collection.models import Library
from apps.providers.services import integrations

CLIENT = "https://claude.ai/oauth/claude-code-client-metadata"
CALLBACK = "http://localhost:3118/callback"
MCP = "http://testserver/api/mcp"
VERIFIER = "v" * 64
CLAUDE = {
    "client_id": CLIENT,
    "client_name": "Claude Code",
    "redirect_uris": ["http://localhost/callback", "http://127.0.0.1/callback"],
    "grant_types": ["authorization_code", "refresh_token"],
    "response_types": ["code"],
    "token_endpoint_auth_method": "none",
}


def challenge(verifier: str = VERIFIER) -> str:
    digest = hashlib.sha256(verifier.encode()).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode()


def request(**changes: Any) -> str:
    """The query a client sends the person's browser to the authorize page with."""
    query = {
        "response_type": "code",
        "client_id": CLIENT,
        "redirect_uri": CALLBACK,
        "code_challenge": challenge(),
        "code_challenge_method": "S256",
        "state": "xyz",
        "scope": "collection",
        "resource": MCP,
        **changes,
    }
    return urlencode({k: v for k, v in query.items() if v is not None})


@pytest.fixture
def documents(monkeypatch: pytest.MonkeyPatch) -> dict[str, dict[str, Any]]:
    """What lies at clients' addresses; anything else can't be fetched."""
    served: dict[str, dict[str, Any]] = {CLIENT: CLAUDE}

    def fetch(self: SafeMetadataFetcher, client_id: str) -> tuple[dict[str, Any], int]:
        if client_id not in served:
            raise CIMDError("could not fetch client_id document")
        return served[client_id], 300

    monkeypatch.setattr(SafeMetadataFetcher, "fetch", fetch)
    return served


@pytest.fixture
def opened(db: None, documents: dict[str, Any]) -> None:
    integrations.save("mcp", enabled=True)


def allow(api: Any, libraries: list[Library] | None = None, **changes: Any) -> dict[str, str]:
    """The person says yes; the parameters the client is sent back with."""
    response = api.post(
        f"/assistant/connect?{request(**changes)}",
        {"allow": True, "library_ids": [str(lib.pk) for lib in libraries or []]},
    )
    assert response.status_code == 200, response.content
    url = urlsplit(response.json()["redirect"])
    assert f"{url.scheme}://{url.netloc}{url.path}" == CALLBACK
    return {key: values[0] for key, values in parse_qs(url.query).items()}


def trade(**form: str) -> Any:
    """A client at the token endpoint: no session, a form."""
    return Client().post("/api/oauth/token", {"client_id": CLIENT, **form})


def tokens_for(api: Any, libraries: list[Library] | None = None) -> dict[str, Any]:
    code = allow(api, libraries)["code"]
    response = trade(
        grant_type="authorization_code", code=code, redirect_uri=CALLBACK, code_verifier=VERIFIER
    )
    assert response.status_code == 200, response.content
    granted: dict[str, Any] = response.json()
    return granted


def mcp(secret: str, method: str = "tools/call", **params: Any) -> Any:
    return Client().post(
        "/api/mcp",
        json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}),
        content_type="application/json",
        headers={"Authorization": f"Bearer {secret}"},
    )


def libraries_seen(secret: str) -> list[str]:
    response = mcp(secret, name="list_libraries", arguments={})
    assert response.status_code == 200, response.content
    return [lib["name"] for lib in response.json()["result"]["structuredContent"]["libraries"]]


def test_a_client_finds_out_how_to_sign_in(opened: None) -> None:
    refused = Client().post("/api/mcp", "{}", content_type="application/json")
    assert refused.status_code == 401
    challenge_ = refused["WWW-Authenticate"]
    document = "http://testserver/.well-known/oauth-protected-resource/api/mcp"
    assert f'resource_metadata="{document}"' in challenge_
    assert 'scope="collection"' in challenge_

    for address in (document, "/.well-known/oauth-protected-resource"):
        resource = Client().get(address).json()
        assert resource["resource"] == MCP
        assert resource["authorization_servers"] == ["http://testserver"]
        assert resource["scopes_supported"] == ["collection"]

    server = Client().get("/.well-known/oauth-authorization-server").json()
    assert server["issuer"] == "http://testserver"
    assert server["authorization_endpoint"] == "http://testserver/oauth/authorize"
    assert server["token_endpoint"] == "http://testserver/api/oauth/token"
    assert server["code_challenge_methods_supported"] == ["S256"]
    assert server["response_types_supported"] == ["code"]
    assert server["grant_types_supported"] == ["authorization_code", "refresh_token"]
    assert server["token_endpoint_auth_methods_supported"] == ["none"]
    assert server["client_id_metadata_document_supported"] is True
    assert server["authorization_response_iss_parameter_supported"] is True
    # Nobody registers themselves: clients are known by their document only.
    assert "registration_endpoint" not in server


def test_closed_until_an_admin_lets_clients_sign_in(
    db: None, documents: dict[str, Any], api: Any
) -> None:
    def closed() -> None:
        assert Client().get("/.well-known/oauth-authorization-server").status_code == 404
        assert Client().get("/.well-known/oauth-protected-resource").status_code == 404
        assert trade(grant_type="refresh_token", refresh_token="x").status_code == 404
        assert api.get(f"/assistant/connect?{request()}").status_code == 404

    closed()  # MCP is off
    integrations.save("mcp", enabled=True, options={"oauth_clients": ""})
    closed()  # MCP with tokens only
    refused = Client().post("/api/mcp", "{}", content_type="application/json")
    assert refused["WWW-Authenticate"] == 'Bearer realm="shelvd"'


def test_the_person_is_asked_and_the_client_gets_in(
    opened: None, user: User, api: Any, library: Library
) -> None:
    Library.objects.create(name="Films", owner=user)
    asked = api.get(f"/assistant/connect?{request()}").json()
    assert asked["client"] == {
        "name": "Claude Code",
        "host": "claude.ai",
        "redirect_host": "localhost",
        "local": True,
    }
    assert asked["library_ids"] == []
    assert asked["redirect"] is None

    back = allow(api, [library])
    assert back["state"] == "xyz"
    assert back["iss"] == "http://testserver"

    granted = trade(
        grant_type="authorization_code",
        code=back["code"],
        redirect_uri=CALLBACK,
        code_verifier=VERIFIER,
    ).json()
    assert granted["token_type"] == "Bearer"
    assert granted["expires_in"] == 3600
    assert granted["scope"] == "collection"
    assert libraries_seen(granted["access_token"]) == ["Games"]

    # Kept as hashes only, like personal tokens.
    stored = get_access_token_model().objects.get()
    assert stored.token != granted["access_token"]
    assert stored.resource == [MCP]

    listed = api.get("/assistant/connections").json()
    assert [(c["name"], c["host"]) for c in listed] == [("Claude Code", "claude.ai")]
    assert [lib["name"] for lib in listed[0]["libraries"]] == ["Games"]
    assert listed[0]["last_used_at"] is not None
    # Asked again, the page starts from what was picked.
    again = api.get(f"/assistant/connect?{request()}").json()
    assert again["library_ids"] == [str(library.pk)]


def test_no_libraries_picked_means_all_of_them(opened: None, user: User, api: Any) -> None:
    Library.objects.create(name="Games", owner=user)
    Library.objects.create(name="Films", owner=user)
    assert libraries_seen(tokens_for(api)["access_token"]) == ["Films", "Games"]


def test_a_code_works_once_and_only_with_its_verifier(opened: None, api: Any) -> None:
    code = allow(api)["code"]
    wrong = trade(
        grant_type="authorization_code", code=code, redirect_uri=CALLBACK, code_verifier="w" * 64
    )
    assert wrong.status_code == 400
    code = allow(api)["code"]
    form = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": CALLBACK,
        "code_verifier": VERIFIER,
    }
    assert trade(**form).status_code == 200
    assert trade(**form).status_code == 400


def test_a_refresh_token_works_once(opened: None, api: Any) -> None:
    first = tokens_for(api)
    second = trade(grant_type="refresh_token", refresh_token=first["refresh_token"])
    assert second.status_code == 200, second.content
    renewed = second.json()
    assert renewed["refresh_token"] != first["refresh_token"]
    assert libraries_seen(renewed["access_token"]) == []
    assert mcp(first["access_token"], "ping").status_code == 401

    # The old one again: somebody else has it. Everything that came from it is void.
    assert (
        trade(grant_type="refresh_token", refresh_token=first["refresh_token"]).status_code == 400
    )
    assert mcp(renewed["access_token"], "ping").status_code == 401
    assert (
        trade(grant_type="refresh_token", refresh_token=renewed["refresh_token"]).status_code == 400
    )


def test_saying_no_goes_back_to_the_client_without_a_code(opened: None, api: Any) -> None:
    response = api.post(f"/assistant/connect?{request()}", {"allow": False})
    back = parse_qs(urlsplit(response.json()["redirect"]).query)
    assert back["error"] == ["access_denied"]
    assert back["state"] == ["xyz"]
    assert back["iss"] == ["http://testserver"]
    assert "code" not in back
    assert not Connection.objects.exists()


def test_disconnecting_ends_what_the_client_holds(
    opened: None, user: User, api: Any, other_api: Any
) -> None:
    granted = tokens_for(api)
    connection = api.get("/assistant/connections").json()[0]
    # Somebody else's connection is none of your business.
    assert other_api.get("/assistant/connections").json() == []
    assert other_api.delete(f"/assistant/connections/{connection['id']}").status_code == 404

    assert api.delete(f"/assistant/connections/{connection['id']}").status_code == 204
    assert mcp(granted["access_token"], "ping").status_code == 401
    assert (
        trade(grant_type="refresh_token", refresh_token=granted["refresh_token"]).status_code == 400
    )
    assert not get_refresh_token_model().objects.exists()


def test_a_client_is_out_once_its_host_is_no_longer_allowed(opened: None, api: Any) -> None:
    granted = tokens_for(api)
    integrations.save("mcp", options={"oauth_clients": "chatgpt.com"})
    assert mcp(granted["access_token"], "ping").status_code == 401
    assert api.get(f"/assistant/connect?{request()}").status_code == 400


def test_somebody_who_may_no_longer_sign_in_is_out(opened: None, user: User, api: Any) -> None:
    granted = tokens_for(api)
    User.objects.filter(pk=user.pk).update(is_active=False)
    assert mcp(granted["access_token"], "ping").status_code == 401


def test_personal_tokens_work_beside_it(opened: None, user: User) -> None:
    secret = tokens.create_token(user, "Test", [])[1]
    assert mcp(secret, "ping").status_code == 200
    assert mcp("shelvd_made-up", "ping").status_code == 401
    assert mcp("made-up", "ping").status_code == 401


@pytest.mark.parametrize(
    "changes",
    [
        {"client_id": "https://evil.example/client.json"},  # a host nobody allowed
        {"client_id": "https://claude.ai/oauth/another"},  # nothing lies there
        {"client_id": "made-up"},
        {"redirect_uri": "https://evil.example/callback"},  # not in the document
        {"redirect_uri": "http://localhost:3118/elsewhere"},
    ],
)
def test_the_person_is_never_sent_to_an_address_that_isnt_the_clients(
    opened: None, documents: dict[str, Any], api: Any, changes: dict[str, str]
) -> None:
    documents["https://evil.example/client.json"] = {
        **CLAUDE,
        "client_id": "https://evil.example/client.json",
    }
    asked = api.get(f"/assistant/connect?{request(**changes)}")
    assert asked.status_code == 400, asked.content
    answered = api.post(f"/assistant/connect?{request(**changes)}", {"allow": True})
    assert answered.status_code == 400
    assert not Connection.objects.exists()


@pytest.mark.parametrize(
    ("changes", "error"),
    [
        ({"code_challenge": None, "code_challenge_method": None}, "invalid_request"),  # no PKCE
        ({"code_challenge_method": "plain"}, "invalid_request"),
        ({"response_type": "token"}, "unauthorized_client"),  # no tokens straight away
        ({"scope": "everything"}, "invalid_scope"),
        ({"resource": "https://elsewhere.example/mcp"}, "invalid_target"),
        ({"resource": "http://testserver/api/mcp/../admin"}, "invalid_target"),
    ],
)
def test_what_cant_be_granted_goes_back_to_the_client_as_an_error(
    opened: None, api: Any, changes: dict[str, Any], error: str
) -> None:
    for response in (
        api.get(f"/assistant/connect?{request(**changes)}"),
        api.post(f"/assistant/connect?{request(**changes)}", {"allow": True}),
    ):
        assert response.status_code == 200, response.content
        url = urlsplit(response.json()["redirect"])
        assert f"{url.scheme}://{url.netloc}{url.path}" == CALLBACK
        back = parse_qs(url.query)
        assert back["error"] == [error], back
        assert back["iss"] == ["http://testserver"]
        assert "code" not in back
    assert not Connection.objects.exists()


def test_the_app_itself_may_be_named_as_what_the_token_is_for(opened: None, api: Any) -> None:
    assert "code" in allow(api, resource="http://testserver")
    assert "code" in allow(api, resource=None)


def test_only_libraries_the_person_sees_can_be_picked(opened: None, api: Any, other: User) -> None:
    theirs = Library.objects.create(name="Bob's", owner=other)
    response = api.post(
        f"/assistant/connect?{request()}", {"allow": True, "library_ids": [str(theirs.pk)]}
    )
    assert response.status_code == 400
    assert not Connection.objects.exists()


def test_signing_in_needs_a_session(opened: None, anon_api: Any) -> None:
    assert anon_api.get(f"/assistant/connect?{request()}").status_code == 401
    assert anon_api.post(f"/assistant/connect?{request()}", {"allow": True}).status_code == 401


class Served(oauth_clients.Fetcher):
    """shelvd's fetcher over a document that is handed to it."""


def test_a_client_that_names_more_ways_to_sign_in_gets_the_one_offered(
    api: Any, opened: None, documents: dict[str, dict[str, Any]], library: Library
) -> None:
    """claude.ai's document as it is served."""
    web = "https://claude.ai/oauth/mcp-oauth-client-metadata"
    back = "https://claude.ai/api/mcp/auth_callback"
    documents[web] = {
        "client_id": web,
        "client_name": "Claude",
        "client_uri": "https://claude.ai",
        "redirect_uris": [back],
        "grant_types": [
            "authorization_code",
            "refresh_token",
            "urn:ietf:params:oauth:grant-type:jwt-bearer",
        ],
        "response_types": ["code"],
        "token_endpoint_auth_method": "none",
    }
    asked = api.get(f"/assistant/connect?{request(client_id=web, redirect_uri=back)}")
    assert asked.status_code == 200, asked.content
    assert asked.json()["client"] == {
        "name": "Claude",
        "host": "claude.ai",
        "redirect_host": "claude.ai",
        "local": False,
    }
    answer = api.post(
        f"/assistant/connect?{request(client_id=web, redirect_uri=back)}",
        {"allow": True, "library_ids": []},
    )
    code = parse_qs(urlsplit(answer.json()["redirect"]).query)["code"][0]
    granted = Client().post(
        "/api/oauth/token",
        {
            "client_id": web,
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": back,
            "code_verifier": VERIFIER,
        },
    )
    assert granted.status_code == 200, granted.content
    assert libraries_seen(granted.json()["access_token"]) == [library.name]
    # One that can't do the code flow at all stays out.
    documents[web] = {**documents[web], "grant_types": ["client_credentials"]}
    other = "https://claude.ai/oauth/other"
    documents[other] = {**documents[web], "client_id": other}
    assert (
        api.get(f"/assistant/connect?{request(client_id=other, redirect_uri=back)}").status_code
        == 400
    )


def fetched(monkeypatch: pytest.MonkeyPatch, document: dict[str, Any]) -> dict[str, Any]:
    monkeypatch.setattr(SafeMetadataFetcher, "fetch", lambda self, client_id: (document, 300))
    result: dict[str, Any] = Served().fetch(document["client_id"])[0]
    return result


def test_redirects_over_plain_http_only_to_the_persons_own_computer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert fetched(monkeypatch, CLAUDE) == CLAUDE
    for address in (
        "http://claude.ai/callback",
        "myapp://callback",
        "http://localhost.evil.example/",
    ):
        with pytest.raises(CIMDError):
            fetched(monkeypatch, {**CLAUDE, "redirect_uris": [address]})


def test_a_client_that_can_do_without_signing_is_a_public_one(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    chatgpt = {
        "client_id": "https://chatgpt.com/oauth/client.json",
        "client_name": "ChatGPT",
        "redirect_uris": ["https://chatgpt.com/connector_platform_oauth_redirect"],
        "token_endpoint_auth_method": "private_key_jwt",
        "token_endpoint_auth_methods_supported": ["none", "private_key_jwt"],
    }
    assert fetched(monkeypatch, chatgpt)["token_endpoint_auth_method"] == "none"
    signing_only = {**chatgpt, "token_endpoint_auth_methods_supported": ["private_key_jwt"]}
    assert fetched(monkeypatch, signing_only)["token_endpoint_auth_method"] == "private_key_jwt"


def test_allowed_hosts_are_exact(db: None) -> None:
    integrations.save("mcp", enabled=True, options={"oauth_clients": "Claude.ai,\n chatgpt.com"})
    assert oauth_clients.allowed_hosts() == ["claude.ai", "chatgpt.com"]
    allowed = oauth_clients.Allowed()
    assert allowed.has_permission(None, "https://claude.ai/oauth/client")
    assert not allowed.has_permission(None, "https://evil-claude.ai/oauth/client")
    assert not allowed.has_permission(None, "https://claude.ai.evil.example/client")
    integrations.save("mcp", enabled=False)
    assert not allowed.has_permission(None, "https://claude.ai/oauth/client")
