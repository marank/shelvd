import json
from collections.abc import Callable
from typing import Any

import pytest
from django.test import Client

from apps.accounts.models import User
from apps.assistant.models import AccessToken
from apps.assistant.services import tokens
from apps.catalog.models import Platform, Release, WorkFact
from apps.collection.models import Item, Library, LibraryMember
from apps.play.models import PlayState
from apps.providers.services import integrations

MODERN = "2026-07-28"


@pytest.fixture
def opened(db: None) -> None:
    integrations.save("mcp", enabled=True)


class Mcp:
    """An MCP client: JSON-RPC over POST with a bearer token."""

    def __init__(self, secret: str, modern: bool = False) -> None:
        self.client, self.secret, self.modern = Client(), secret, modern

    def post(self, body: Any, headers: dict[str, str] | None = None) -> Any:
        sent = {"Authorization": f"Bearer {self.secret}", **(headers or {})}
        if self.modern:
            sent.setdefault("MCP-Protocol-Version", MODERN)
        data = body if isinstance(body, str) else json.dumps(body)
        return self.client.post("/api/mcp", data, content_type="application/json", headers=sent)

    def request(
        self,
        method: str,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> Any:
        params = dict(params or {})
        if self.modern:
            params["_meta"] = {"io.modelcontextprotocol/protocolVersion": MODERN}
        return self.post({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, headers)

    def call(self, name: str, **arguments: Any) -> dict[str, Any]:
        response = self.request("tools/call", {"name": name, "arguments": arguments})
        assert response.status_code == 200, response.content
        result: dict[str, Any] = response.json()["result"]
        return result

    def ask(self, name: str, **arguments: Any) -> dict[str, Any]:
        result = self.call(name, **arguments)
        assert not result.get("isError"), result
        assert json.loads(result["content"][0]["text"]) == result["structuredContent"]
        structured: dict[str, Any] = result["structuredContent"]
        return structured


@pytest.fixture
def mcp(opened: None, user: User) -> Mcp:
    return Mcp(tokens.create_token(user, "Test", [])[1])


def titles(result: dict[str, Any]) -> list[str]:
    return [game["title"] for game in result["games"]]


def test_closed_until_an_admin_opens_it(user: User, api: Any, other_api: Any) -> None:
    secret = tokens.create_token(user, "Test", [])[1]
    assert Mcp(secret).request("ping").status_code == 404
    assert api.get("/assistant/tokens").json()["enabled"] is False
    # Like every integration: listed for everyone, switched by admins.
    listed = {p["name"]: p for p in api.get("/lookup/providers").json()}
    assert (listed["mcp"]["kind"], listed["mcp"]["enabled"]) == ("assistant", False)
    assert other_api.patch("/integrations/mcp", {"enabled": True}).status_code == 403
    assert api.patch("/integrations/mcp", {"enabled": True}).status_code == 200
    assert Mcp(secret).request("ping").json() == {"jsonrpc": "2.0", "id": 1, "result": {}}
    assert api.get("/assistant/tokens").json()["enabled"] is True


def test_only_with_a_token_and_never_from_a_foreign_page(mcp: Mcp, user: User, api: Any) -> None:
    for secret in ("", "shelvd_wrong", "something"):
        refused = Mcp(secret).request("ping")
        assert refused.status_code == 401
        assert refused["WWW-Authenticate"].startswith("Bearer")
    # A signed-in browser session is no way in.
    assert api.client.post("/api/mcp", "{}", content_type="application/json").status_code == 401
    assert mcp.request("ping", headers={"Origin": "https://evil.example"}).status_code == 403
    assert mcp.request("ping", headers={"Origin": "http://localhost:8080"}).status_code == 200
    got = mcp.client.get("/api/mcp", headers={"Authorization": f"Bearer {mcp.secret}"})
    assert (got.status_code, got["Allow"]) == (405, "POST")
    assert mcp.post("{not json").json()["error"]["code"] == -32700
    assert (
        mcp.post([{"jsonrpc": "2.0", "id": 1, "method": "ping"}]).json()["error"]["code"] == -32600
    )
    assert mcp.post("x" * 70_000).status_code == 413

    user.is_active = False
    user.save()
    assert mcp.request("ping").status_code == 401


def test_older_clients_shake_hands(mcp: Mcp) -> None:
    hello = mcp.request("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}})
    result = hello.json()["result"]
    assert result["protocolVersion"] == "2025-06-18"
    assert result["capabilities"] == {"tools": {}}
    assert result["serverInfo"]["name"] == "shelvd"
    assert "resultType" not in result
    # A version we don't know is answered with one we do.
    newer = mcp.request("initialize", {"protocolVersion": "2099-01-01"}).json()["result"]
    assert newer["protocolVersion"] == "2025-11-25"

    noted = mcp.post({"jsonrpc": "2.0", "method": "notifications/initialized"})
    assert (noted.status_code, noted.content) == (202, b"")
    listed = mcp.request("tools/list").json()["result"]
    assert [tool["name"] for tool in listed["tools"]] == [
        "search_games",
        "get_game",
        "list_values",
        "list_libraries",
        "series_overview",
        "collection_stats",
        "list_upcoming",
        "play_history",
        "my_lists",
        "check_titles",
        "propose_changes",
        "add_to_wishlist",
        "update_wishlist",
    ]
    writing = {"propose_changes", "add_to_wishlist", "update_wishlist"}
    for tool in listed["tools"]:
        assert tool["inputSchema"]["type"] == "object"
        assert tool["annotations"]["readOnlyHint"] is (tool["name"] not in writing)
        assert tool["annotations"]["destructiveHint"] is (tool["name"] == "update_wishlist")
    unknown = mcp.request("resources/list")
    assert (unknown.status_code, unknown.json()["error"]["code"]) == (200, -32601)
    assert mcp.request("tools/call", {"name": "delete_all"}).json()["error"]["code"] == -32602


def test_changes_are_only_proposed(
    mcp: Mcp, api: Any, library: Library, stocked: dict[str, Item]
) -> None:
    game = mcp.ask("search_games", query="Sonic")["games"][0]["id"]
    copy = mcp.ask("get_game", game_id=game)["copies"][0]["copy_id"]
    assert copy == str(stocked["sonic"].pk)
    asked = mcp.call("propose_changes", changes=[{"game_ids": [game], "set": {"owner": "Robin"}}])
    assert asked["isError"] is True
    made = mcp.ask(
        "propose_changes",
        changes=[{"copy_ids": [copy], "set": {"owner": "Robin"}}],
        new_names=["Robin"],
    )
    path = f"/assistant/changes/{made['proposal_id']}"
    assert made["review_at"] == f"http://testserver{path}"
    # The token that proposed them can't apply them.
    bearer = {"Authorization": f"Bearer {mcp.secret}"}
    refused = mcp.client.post(f"/api{path}/apply", "{}", "application/json", headers=bearer)
    assert refused.status_code == 401
    seen = api.get(path).json()
    assert api.post(f"{path}/apply", {"version": seen["version"]}).status_code == 200
    stocked["sonic"].refresh_from_db()
    assert str(stocked["sonic"].owner) == "Robin"


def test_the_2026_revision_needs_no_handshake(opened: None, user: User) -> None:
    mcp = Mcp(tokens.create_token(user, "Test", [])[1], modern=True)
    found = mcp.request("server/discover").json()["result"]
    assert found["resultType"] == "complete"
    assert found["supportedVersions"][0] == MODERN
    assert (found["ttlMs"], found["cacheScope"]) == (300_000, "private")
    assert found["capabilities"] == {"tools": {}}
    listed = mcp.request("tools/list", headers={"Mcp-Method": "tools/list"}).json()["result"]
    assert (listed["resultType"], listed["cacheScope"]) == ("complete", "private")
    called = mcp.request(
        "tools/call", {"name": "list_libraries"}, headers={"Mcp-Name": "list_libraries"}
    ).json()["result"]
    assert called["resultType"] == "complete"
    assert "ttlMs" not in called

    def code(response: Any) -> tuple[int, int]:
        return response.status_code, response.json()["error"]["code"]

    assert code(mcp.request("resources/list")) == (404, -32601)
    assert code(mcp.request("tools/list", headers={"Mcp-Method": "tools/call"})) == (400, -32020)
    wrong_name = mcp.request(
        "tools/call", {"name": "get_game"}, headers={"Mcp-Name": "list_values"}
    )
    assert code(wrong_name) == (400, -32020)
    assert code(mcp.request("tools/list", headers={"MCP-Protocol-Version": "2025-11-25"})) == (
        400,
        -32020,
    )
    future = {"_meta": {"io.modelcontextprotocol/protocolVersion": "2099-01-01"}}
    body = {"jsonrpc": "2.0", "id": 7, "method": "tools/list", "params": future}
    refused = mcp.post(body, {"MCP-Protocol-Version": "2099-01-01"})
    assert code(refused) == (400, -32022)
    assert refused.json()["error"]["data"]["requested"] == "2099-01-01"


def test_search_finds_games_not_copies(
    mcp: Mcp,
    user: User,
    library: Library,
    stocked: dict[str, Item],
    nds: Platform,
) -> None:
    zelda, sonic, mk8 = (stocked[name].release for name in ("zelda", "sonic", "mk8"))
    WorkFact.objects.create(work=zelda.work, source="hltb", values={"main": 50, "complete": 190})
    WorkFact.objects.create(work=sonic.work, source="hltb", values={"main": 6})
    WorkFact.objects.create(work=zelda.work, source="opencritic", values={"score": 97})
    PlayState.objects.create(user=user, work=zelda.work, platform=zelda.platform, status="paused")
    PlayState.objects.create(user=user, work=sonic.work, platform=nds, status="finished")
    # A second copy on another platform, and a game that was sold.
    port = Release.objects.create(work=zelda.work, platform=nds, region="pal")
    Item.objects.create(library=library, release=port, purchase_price="59.99", notes="secret")
    Item.objects.filter(pk=stocked["mk8"].pk).update(status="sold")

    everything = mcp.ask("search_games")
    assert (everything["library"], everything["total"]) == ("Games", 2)
    assert titles(everything) == ["Sonic Rush", "Zelda: Breath of the Wild"]
    game = everything["games"][1]
    assert game == {
        "id": str(zelda.work_id),
        "title": "Zelda: Breath of the Wild",
        "platforms": sorted([nds.name, zelda.platform.name]),
        "genres": ["Adventure", "RPG"],
        "series": [],
        "publishers": ["Nintendo"],
        "first_released": 2017,
        "hours_main_story": 50.0,
        "hours_completionist": 190.0,
        "critic_score": 97.0,
        "play_status": "paused",
        "my_rating": None,
        "play_status_by_platform": {nds.name: "unplayed", zelda.platform.name: "paused"},
    }
    assert titles(mcp.ask("search_games", include_sold=True))[0] == mk8.work.title

    assert titles(mcp.ask("search_games", genres=["rpg"])) == ["Zelda: Breath of the Wild"]
    assert titles(mcp.ask("search_games", platforms=["NDS", "nintendo ds"])) == [
        "Sonic Rush",
        "Zelda: Breath of the Wild",
    ]
    assert titles(mcp.ask("search_games", max_hours=10)) == ["Sonic Rush"]
    assert titles(mcp.ask("search_games", min_score=90)) == ["Zelda: Breath of the Wild"]
    assert titles(mcp.ask("search_games", play_status=["paused", "started"])) == [
        "Zelda: Breath of the Wild"
    ]
    assert titles(mcp.ask("search_games", released_until=2010)) == ["Sonic Rush"]
    assert titles(mcp.ask("search_games", query="sega")) == ["Sonic Rush"]
    assert titles(mcp.ask("search_games", sort="longest", limit=1)) == ["Zelda: Breath of the Wild"]
    unknown = mcp.ask("search_games", include_sold=True, max_hours=10, include_unknown_length=True)
    assert titles(unknown) == ["Mario Kart 8 Deluxe", "Sonic Rush"]
    # Nothing private, anywhere.
    assert "59.99" not in json.dumps(everything)
    assert "secret" not in json.dumps(everything)

    wrong = mcp.call("search_games", genre="RPG", limit=500)
    assert wrong["isError"] is True
    assert "genre" in wrong["content"][0]["text"]
    assert "limit" in wrong["content"][0]["text"]


def test_details_and_values(
    mcp: Mcp, user: User, library: Library, stocked: dict[str, Item], nds: Platform
) -> None:
    zelda = stocked["zelda"].release
    zelda.work.summaries = {"en": "Link wakes up."}
    zelda.work.game_modes = ["single_player"]
    zelda.work.save()
    Item.objects.filter(pk=stocked["zelda"].pk).update(purchase_price="59.99", notes="signed")
    PlayState.objects.create(
        user=user, work=zelda.work, platform=zelda.platform, status="finished", completed=True
    )
    game = mcp.ask("get_game", game_id=str(zelda.work_id))
    assert game["summary"] == "Link wakes up."
    assert game["summary_languages"] == ["en"]
    assert game["developers"] == ["Nintendo EPD"]
    assert game["modes"] == ["Single player"]
    assert game["copies"][0]["platform"] == zelda.platform.name
    assert game["copies"][0]["publisher"] == "Nintendo"
    assert game["play"] == [
        {
            "platform": zelda.platform.name,
            "status": "finished",
            "completed_100_percent": True,
            "finished_on": None,
        }
    ]
    assert "59.99" not in json.dumps(game)
    assert "signed" not in json.dumps(game)
    missing = mcp.call("get_game", game_id="00000000-0000-0000-0000-000000000000")
    assert missing["isError"] is True

    genres = mcp.ask("list_values", field="genres")
    assert genres["values"] == [
        {"name": "Adventure", "count": 1},
        {"name": "Platformer", "count": 1},
        {"name": "Racing", "count": 1},
        {"name": "RPG", "count": 1},
    ]
    statuses = mcp.ask("list_values", field="play_status")["values"]
    assert statuses == [{"name": "unplayed", "count": 2}, {"name": "finished", "count": 1}]
    assert mcp.call("list_values", field="prices")["isError"] is True


def test_a_token_reads_what_its_person_may_and_no_more(
    opened: None, user: User, other: User, library: Library, stocked: dict[str, Item], api: Any
) -> None:
    second = Library.objects.create(name="Retro", owner=user)
    foreign = Library.objects.create(name="Bob's", owner=other)
    created = api.post("/assistant/tokens", {"name": " Laptop ", "library_ids": [str(second.pk)]})
    assert created.status_code == 201, created.json()
    secret = created.json()["secret"]
    assert secret.startswith("shelvd_")
    assert created.json()["token"]["hint"] == secret[-4:]
    assert secret not in json.dumps(api.get("/assistant/tokens").json())
    assert AccessToken.objects.get().token_hash != secret
    assert api.post("/assistant/tokens", {"name": " "}).status_code == 400
    assert (
        api.post("/assistant/tokens", {"name": "x", "library_ids": [str(foreign.pk)]}).status_code
        == 400
    )

    narrow = Mcp(secret)
    assert [lib["name"] for lib in narrow.ask("list_libraries")["libraries"]] == ["Retro"]
    assert narrow.ask("search_games")["total"] == 0
    assert narrow.call("search_games", library="Games")["isError"] is True

    wide = Mcp(tokens.create_token(user, "All", [])[1])
    assert [lib["name"] for lib in wide.ask("list_libraries")["libraries"]] == ["Games", "Retro"]
    several = wide.call("search_games")
    assert several["isError"] is True
    assert '"Retro"' in several["content"][0]["text"]
    assert wide.ask("search_games", library="games")["total"] == 3
    assert wide.ask("search_games", library=str(library.pk))["total"] == 3
    assert wide.call("search_games", library="Bob's")["isError"] is True

    # Bob as a viewer of "Games": his own play status, and gone with his membership.
    LibraryMember.objects.create(library=library, user=other, role="viewer")
    PlayState.objects.create(
        user=user, work=stocked["sonic"].release.work, platform=stocked["sonic"].release.platform,
        status="finished",
    )  # fmt: skip
    bob = Mcp(tokens.create_token(other, "Bob", [library.pk])[1])
    assert bob.ask("search_games", play_status=["finished"])["total"] == 0
    assert bob.ask("list_libraries")["libraries"][0]["your_role"] == "viewer"
    LibraryMember.objects.filter(user=other).delete()
    assert bob.ask("list_libraries")["libraries"] == []
    assert bob.call("search_games")["isError"] is True

    # Removing a token closes the door; only its owner can.
    token_id = created.json()["token"]["id"]
    assert Mcp(secret).request("ping").status_code == 200
    assert AccessToken.objects.get(pk=token_id).last_used_at is not None
    assert Client().delete(f"/api/assistant/tokens/{token_id}").status_code == 401
    assert api.delete(f"/assistant/tokens/{token_id}").status_code == 204
    assert narrow.request("ping").status_code == 401


def test_tools_know_what_the_person_liked(
    user: User, library: Library, make_release: Callable[..., Release], switch: Platform
) -> None:
    from apps.assistant.services import tools
    from apps.play.models import WorkRating

    for title, rating in (("Hades", 9), ("Celeste", 10), ("Tetris", None)):
        release = make_release(title, switch)
        Item.objects.create(library=library, release=release)
        if rating:
            WorkRating.objects.create(user=user, work=release.work, rating=rating)
    ctx = tools.Context(user, [library])

    def found(**wanted: Any) -> list[tuple[str, int | None]]:
        games = tools.call(ctx, "search_games", wanted)["games"]
        return [(game["title"], game["my_rating"]) for game in games]

    assert found(sort="my_favourites") == [("Celeste", 10), ("Hades", 9), ("Tetris", None)]
    assert found(min_my_rating=10) == [("Celeste", 10)]
