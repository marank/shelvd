# ruff: noqa: E501
import io
import json
from collections.abc import Callable
from datetime import timedelta
from typing import Any

import httpx
import pytest
from django.utils import timezone, translation
from PIL import Image

from apps.accounts.models import User
from apps.catalog.models import Platform, Release, WorkFact
from apps.collection.models import Item, Library
from apps.core.services import remote
from apps.providers.services import covers, facts
from apps.providers.services.importer import import_record
from apps.providers.services.integrations import config, encrypt, save
from apps.providers.sources import GameRecord, ProviderError
from apps.providers.sources.base import FactRecord
from apps.providers.sources.igdb import IGDBSource
from apps.providers.sources.opencritic import OpenCriticSource
from apps.providers.sources.screenscraper import ScreenScraperSource
from apps.providers.sources.thegamesdb import TheGamesDBSource

from .fakes import response, router

KEY = "opencritic"


class FakeFacts:
    """A facts source whose search brings the values along, as most do."""

    name = "opencritic"

    def __init__(self) -> None:
        self.searches: list[str] = []
        self.down = False

    def _known(self) -> list[FactRecord]:
        values = {"score": 97.2, "recommended": 99.0}
        return [
            FactRecord(
                KEY, "101", "Super Mario Odyssey", "https://facts.example/101", values=values
            ),
            FactRecord(KEY, "7", "Mario Kart", "https://facts.example/7"),
        ]

    def search(self, query: str) -> list[FactRecord]:
        if self.down:
            raise ProviderError("The facts source is down.")
        self.searches.append(query)
        return self._known()

    def get(self, external_id: str) -> FactRecord | None:
        return next((r for r in self._known() if r.external_id == external_id), None)


@pytest.fixture
def source(db: None, monkeypatch: pytest.MonkeyPatch) -> FakeFacts:
    """Stands where OpenCritic is, while that integration is switched on."""
    save(KEY, enabled=True, secrets={"rapidapi_key": "key"})
    fake = FakeFacts()
    monkeypatch.setattr(
        facts, "fact_source", lambda name: fake if name == KEY and config(KEY).active else None
    )
    return fake


@pytest.fixture
def mario(make_release: Callable[..., Release], switch: Platform) -> Release:
    return make_release("Super Mario Odyssey", switch)


def test_refresh_cache_and_staleness(source: FakeFacts, mario: Release, api: Any) -> None:
    work = mario.work
    fact = facts.refresh(work, KEY)
    assert fact is not None
    assert fact.values == {"score": 97.2, "recommended": 99.0}
    assert len(source.searches) == 1
    assert facts.refresh(work, KEY) == fact
    assert len(source.searches) == 1
    # Facts appear on the release.
    body = api.get(f"/catalog/releases/{mario.pk}").json()
    assert body["facts"][KEY]["values"]["score"] == 97.2
    # Stale after max age: opening the game refreshes it.
    WorkFact.objects.update(fetched_at=timezone.now() - timedelta(days=31))
    assert api.post(f"/catalog/works/{work.pk}/facts/refresh").json() == {"refreshed": True}
    assert len(source.searches) == 2
    assert api.post(f"/catalog/works/{work.pk}/facts/refresh").json() == {"refreshed": False}
    assert api.post(f"/catalog/works/{work.pk}/facts/refresh?force=true").json() == {
        "refreshed": True
    }


def test_no_match_failures_and_pinning(
    source: FakeFacts, make_release: Callable[..., Release], switch: Platform, api: Any
) -> None:
    work = make_release("Totally Unknown Game", switch).work
    fact = facts.refresh(work, KEY)
    assert fact is not None
    assert fact.status == "missing"
    assert fact.values == {}
    # A failing source keeps the cache and records the error.
    source.down = True
    assert facts.refresh(work, KEY, force=True) == fact
    assert "down" in config(KEY).row.last_error  # type: ignore[union-attr]
    candidates = api.get(f"/catalog/works/{work.pk}/facts/{KEY}/candidates", {"q": "mario"})
    assert candidates.status_code == 502
    source.down = False
    listed = api.get(f"/catalog/works/{work.pk}/facts/{KEY}/candidates", {"q": "mario"}).json()
    assert [c["external_id"] for c in listed] == ["101", "7"]
    pinned = api.put(f"/catalog/works/{work.pk}/facts/{KEY}", {"external_id": "101"}).json()
    assert (pinned["pinned"], pinned["title"]) == (True, "Super Mario Odyssey")
    # Pinned: refreshing reads that entry again, it doesn't search.
    WorkFact.objects.update(fetched_at=None)
    searched = len(source.searches)
    assert facts.refresh(work, KEY).title == "Super Mario Odyssey"  # type: ignore[union-attr]
    assert len(source.searches) == searched
    assert api.put(f"/catalog/works/{work.pk}/facts/{KEY}", {"external_id": "x"}).status_code == 404
    assert api.delete(f"/catalog/works/{work.pk}/facts/{KEY}").status_code == 204
    assert not WorkFact.objects.filter(work=work).exists()
    save(KEY, enabled=False)
    assert api.get(f"/catalog/works/{work.pk}/facts/{KEY}/candidates").status_code == 400
    assert (
        api.put(f"/catalog/works/{work.pk}/facts/{KEY}", {"external_id": "101"}).status_code == 400
    )


def test_best_match() -> None:
    from apps.providers.sources.base import FactRecord

    def r(title: str) -> FactRecord:
        return FactRecord(source="x", external_id=title, title=title)

    assert facts.best_match("Dave the Diver", [r("Dave The Diver: Complete Edition")]) is not None
    assert facts.best_match("Zelda", [r("Mario")]) is None
    best = facts.best_match("Metroid Prime 4", [r("Metroid Prime 3"), r("Metroid Prime 4")])
    assert best is not None
    assert best.title == "Metroid Prime 4"
    kawashima = r("Dr Kawashima's Brain Training for Nintendo Switch")
    assert facts.best_match("Dr Kawashima's Brain Training", [kawashima]) is kawashima
    assert facts.best_match("Metroid Prime", [r("Metroid Prime 3")], exact=True) is None
    # Pairs under one entry, accents folded.
    pair = r("Pokémon Omega Ruby and Alpha Sapphire")
    assert facts.best_match("Pokemon Alpha Sapphire", [pair], exact=True) is pair
    assert facts.best_match("Pokémon Y", [r("Pokémon Yellow"), xy := r("Pokémon X and Y")]) is xy
    assert facts.title_forms("Ratchet & Clank") == ["Ratchet & Clank"]
    assert (
        facts.best_match("Pokémon White 2", [r("Pokémon Blaze Black 2 and Volt White 2")]) is None
    )


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("Super Mario Odyssey", [("Super Mario Odyssey", False)]),
        ("As Dusk Falls: Special Edition", [("As Dusk Falls: Special Edition", False), ("As Dusk Falls", False)]),
        ("Darksiders Warmastered Edition", [("Darksiders Warmastered Edition", False), ("Darksiders Warmastered", False), ("Darksiders", False)]),
        ("ATOMIK: RunGunJumpGun", [("ATOMIK: RunGunJumpGun", False), ("ATOMIK RunGunJumpGun", False), ("RunGunJumpGun", True)]),
        ("Agatha Christie - Murder on the Orient Express", [("Agatha Christie - Murder on the Orient Express", False), ("Agatha Christie Murder on the Orient Express", False), ("Murder on the Orient Express", True)]),
        ("Pokémon Black Version 2", [("Pokémon Black Version 2", False), ("Pokémon Black 2", False)]),
        ("Zelda: Botw", [("Zelda: Botw", False), ("Zelda Botw", False), ("Botw", True)]),
        ("Zelda: II", [("Zelda: II", False), ("Zelda II", False)]),
    ],
)  # fmt: skip
def test_fact_titles(title: str, expected: list[tuple[str, bool]]) -> None:
    assert facts.fact_titles(title) == expected


def test_find_tries_shorter_titles() -> None:
    from apps.providers.sources.base import FactRecord

    asked: list[str] = []

    class Source:
        def search(self, query: str) -> list[FactRecord]:
            asked.append(query)
            names = {
                "Darksiders": ["Darksiders", "Darksiders II"],
                "RunGunJumpGun": ["RunGunJumpGun"],
            }
            return [FactRecord(source="x", external_id=n, title=n) for n in names.get(query, [])]

    found = facts.find(Source(), "Darksiders Warmastered Edition")  # type: ignore[arg-type]
    assert found is not None
    assert found.title == "Darksiders"
    assert asked == ["Darksiders Warmastered Edition", "Darksiders Warmastered", "Darksiders"]
    found = facts.find(Source(), "ATOMIK: RunGunJumpGun")  # type: ignore[arg-type]
    assert found is not None
    assert found.title == "RunGunJumpGun"
    assert facts.find(Source(), "Nothing: Here") is None  # type: ignore[arg-type]


def test_figures_have_no_facts(
    source: FakeFacts, make_release: Callable[..., Release], switch: Platform
) -> None:
    figure = make_release("Super Mario Odyssey", switch).work
    figure.media_type = "toy"
    figure.save()
    assert facts.refresh(figure, KEY) is None
    assert facts.refresh_batch(KEY, 5) == 0
    assert not source.searches
    assert not WorkFact.objects.exists()


def test_refresh_batch(
    source: FakeFacts, make_release: Callable[..., Release], switch: Platform
) -> None:
    make_release("Super Mario Odyssey", switch)
    make_release("Unknown", switch)
    assert facts.refresh_batch(KEY, 5) == 2
    assert facts.refresh_batch(KEY, 5) == 0  # all fresh
    save(KEY, enabled=False)
    assert facts.refresh_batch(KEY, 5) == 0


def test_opencritic(db: None, monkeypatch: pytest.MonkeyPatch, mario: Release) -> None:
    save("opencritic", enabled=True, secrets={"rapidapi_key": "key"})
    seen: list[dict[str, Any]] = []

    def handler(url: str, **kwargs: Any) -> httpx.Response:
        seen.append(kwargs)
        if url.endswith("/game/search"):
            return response(json=[{"id": 4504, "name": "Super Mario Odyssey"}, {"name": "no id"}])
        if url.endswith("/game/4504"):
            return response(json={"id": 4504, "name": "Super Mario Odyssey", "topCriticScore": 97.2,
                                  "percentRecommended": 99, "firstReleaseDate": "2017-10-27"})  # fmt: skip
        return response(404, json={})

    monkeypatch.setattr("httpx.get", router({"https://opencritic-api.p.rapidapi.com": handler}))
    fact = facts.refresh(mario.work, "opencritic")
    assert fact is not None
    assert fact.values == {"score": 97.2, "recommended": 99.0}
    assert fact.url == "https://opencritic.com/game/4504/super-mario-odyssey"
    assert seen[0]["headers"]["X-RapidAPI-Key"] == "key"
    assert OpenCriticSource().get("1") is None
    assert OpenCriticSource().test() == "1 Treffer für „Zelda“"
    monkeypatch.setattr(
        "httpx.get",
        router({"https://opencritic-api.p.rapidapi.com": lambda *a, **k: response(json={"x": 1})}),
    )
    with pytest.raises(ProviderError):
        OpenCriticSource().search("x")


TGDB = {
    "data": {"games": [{"id": 1, "game_title": "Super Mario Odyssey", "platform": 4971, "region_id": 6},
                       {"id": 2, "game_title": "Super Mario Odyssey", "platform": 1}]},
    "include": {"boxart": {"base_url": {"original": "https://cdn.thegamesdb.net/images/original/"},
                           "data": {"1": [{"side": "front", "filename": "boxart/front/1.jpg", "resolution": "600x980"},
                                          {"side": "back", "filename": "boxart/back/1.jpg"}],
                                    "2": [{"side": "front", "filename": "boxart/front/2.jpg"}]}}},
}  # fmt: skip
SS = {"response": {"jeux": [{"id": "9", "noms": [{"text": "Super Mario Odyssey"}], "systeme": {"id": "225"},
      "medias": [{"type": "box-2D", "region": "eu", "url": "https://neoclone.screenscraper.fr/api2/mediaJeu.php?devid=secret&media=box-2D(eu)"},
                 {"type": "ss", "url": "https://neoclone.screenscraper.fr/x"}]}, {"noms": []}],
      "ssuser": {"requeststoday": 3, "maxrequestsperday": 20000}}}  # fmt: skip
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64


@pytest.fixture
def cover_sources(db: None, monkeypatch: pytest.MonkeyPatch) -> None:
    save("thegamesdb", enabled=True, secrets={"api_key": "k"})
    save("screenscraper", enabled=True, options={"user": "me"},
         secrets={"dev_id": "d", "dev_password": "p", "password": "pw"})  # fmt: skip
    monkeypatch.setattr(
        "httpx.get",
        router({
            "https://api.thegamesdb.net": lambda *a, **k: response(json=TGDB),
            "https://api.screenscraper.fr": lambda *a, **k: response(json=SS),
            "https://cdn.thegamesdb.net": lambda *a, **k: response(content=PNG, ctype="image/png"),
            "https://neoclone.screenscraper.fr": lambda *a, **k: response(content=b"x", ctype="text/html"),
        }),
    )  # fmt: skip


def test_cover_sources(cover_sources: None) -> None:
    tgdb = TheGamesDBSource().covers("Super Mario Odyssey", "switch")
    assert [(c.platform, c.region, c.width) for c in tgdb] == [
        ("switch", "pal", 600),
        ("pc", "", None),
    ]
    ss = ScreenScraperSource().covers("Super Mario Odyssey", "switch")
    assert [(c.platform, c.region) for c in ss] == [("switch", "pal")]
    assert ScreenScraperSource().test() == "OK – heute 3 von 20000 Abfragen"


def test_cover_flow(cover_sources: None, mario: Release, api: Any) -> None:
    path = f"/catalog/releases/{mario.pk}/cover-candidates"
    answers = [api.get(path, {"source": s}).json() for s in ("thegamesdb", "screenscraper")]
    assert [(a["source"], a["error"], len(a["candidates"])) for a in answers] == [
        ("thegamesdb", "", 2),
        ("screenscraper", "", 1),
    ]
    listed = [c for a in answers for c in a["candidates"]]
    # A source that isn't set up, or none at all.
    assert api.get(path, {"source": "nowhere"}).status_code == 404
    assert api.get(path).status_code == 422
    # Credentials never leave the server.
    assert "secret" not in json.dumps(listed)
    token = listed[0]["token"]
    preview = api.get("/catalog/cover-preview", {"token": token})
    assert (preview.status_code, preview["Content-Type"]) == (200, "image/png")
    # Not an image → refused; foreign hosts or tampered tokens → refused.
    assert api.get("/catalog/cover-preview", {"token": listed[2]["token"]}).status_code == 502
    evil = encrypt(json.dumps({"source": "thegamesdb", "url": "https://evil.example/x.png"}))
    assert api.get("/catalog/cover-preview", {"token": evil}).status_code == 400
    plain = encrypt(json.dumps({"source": "thegamesdb", "url": "http://cdn.thegamesdb.net/x.png"}))
    assert api.get("/catalog/cover-preview", {"token": plain}).status_code == 400
    assert api.get("/catalog/cover-preview", {"token": "garbage"}).status_code == 400
    applied = api.post(f"/catalog/releases/{mario.pk}/cover-from", {"token": token}).json()
    assert applied["cover_url"]
    assert applied["cover_source"] == "thegamesdb"


def tgdb_games(*games: tuple[int, str, int, int | None, str]) -> dict[str, Any]:
    """TheGamesDB's answer for (id, title, platform, region id, resolution) rows."""
    return {
        "data": {"games": [{"id": i, "game_title": t, "platform": p, "region_id": r} for i, t, p, r, _ in games]},
        "include": {"boxart": {"base_url": {"original": "https://cdn.thegamesdb.net/images/original/"},
                               "data": {str(g[0]): [{"side": "front", "filename": f"{g[0]}.jpg", "resolution": g[4]}] for g in games}}},
    }  # fmt: skip


def tgdb_routes(monkeypatch: pytest.MonkeyPatch, answer: dict[str, Any]) -> list[str]:
    """Answers TheGamesDB with `answer`; returns the list of image URLs fetched."""
    save("thegamesdb", enabled=True, secrets={"api_key": "k"})
    fetched: list[str] = []

    def image(url: str, **kwargs: Any) -> httpx.Response:
        fetched.append(url)
        return response(content=PNG, ctype="image/png")

    monkeypatch.setattr(
        "httpx.get",
        router({"https://api.thegamesdb.net": lambda *a, **k: response(json=answer),
                "https://cdn.thegamesdb.net": image}),
    )  # fmt: skip
    return fetched


@pytest.mark.parametrize(
    ("region", "expected"),
    [("pal", "3.jpg"), ("de", "3.jpg"), ("jp", "4.jpg"), ("kr", "3.jpg")],
)
def test_platform_cover_picks_game_platform_region(
    db: None,
    make_release: Callable[..., Release],
    switch: Platform,
    monkeypatch: pytest.MonkeyPatch,
    region: str,
    expected: str,
) -> None:
    release = make_release("Pokémon: Odyssey", switch, region=region)
    fetched = tgdb_routes(monkeypatch, tgdb_games(
        (1, "Pokemon Odyssey", 1, 6, "2000x3000"),  # other platform
        (2, "Pokemon Odyssey [Limited Edition]", 4971, 6, "2000x3000"),  # other edition
        (3, "Pokemon Odyssey", 4971, 6, "600x900"),
        (4, "POKÉMON ODYSSEY", 4971, 4, "600x900"),
        (5, "Pokemon Odyssey", 4971, 6, "100x150"),
        (6, "Pac-Man", 4971, 6, "2000x3000"),  # search noise
    ))  # fmt: skip
    assert covers.take_platform_cover(release) is True
    assert fetched[0].endswith(expected)
    assert release.cover_source == "thegamesdb"


def test_platform_cover_asks_only_quick_sources(
    cover_sources: None, mario: Release, monkeypatch: pytest.MonkeyPatch
) -> None:
    save("thegamesdb", enabled=False, secrets={"api_key": "k"})
    # The fixture's ScreenScraper has a matching cover, but must not be asked.
    assert covers.take_platform_cover(mario) is False


def test_platform_cover_failures(mario: Release, monkeypatch: pytest.MonkeyPatch) -> None:
    save("thegamesdb", enabled=True, secrets={"api_key": "k"})
    monkeypatch.setattr("httpx.get", router({}))
    assert covers.take_platform_cover(mario) is False
    assert "TheGamesDB" in config("thegamesdb").row.last_error  # type: ignore[union-attr]

    answer = tgdb_games((1, "Super Mario Odyssey", 4971, 6, "600x900"))
    monkeypatch.setattr(
        "httpx.get",
        router({"https://api.thegamesdb.net": lambda *a, **k: response(json=answer),
                "https://cdn.thegamesdb.net": lambda *a, **k: response(content=b"x", ctype="text/html")}),
    )  # fmt: skip
    assert covers.take_platform_cover(mario) is False
    assert not mario.cover


def test_import_splits_covers(db: None, switch: Platform, monkeypatch: pytest.MonkeyPatch) -> None:
    igdb_cover = lambda *a, **k: response(content=PNG, ctype="image/png")  # noqa: E731
    answer = tgdb_games((1, "Super Mario Odyssey", 4971, 6, "600x900"))
    monkeypatch.setattr(
        "httpx.get",
        router({"https://api.thegamesdb.net": lambda *a, **k: response(json=answer),
                "https://cdn.thegamesdb.net": igdb_cover,
                "https://images.igdb.com": igdb_cover}),
    )  # fmt: skip
    save("thegamesdb", enabled=True, secrets={"api_key": "k"})
    record = GameRecord(provider="igdb", external_id="7", title="Super Mario Odyssey",
                        cover_url="https://images.igdb.com/x.jpg")  # fmt: skip
    release = import_record(record, switch, "pal")
    assert release.cover_source == "thegamesdb"
    assert release.cover
    assert release.work.cover
    assert release.work.cover.name != release.cover.name

    # No box art for this platform: the release has none and shows the game's.
    other = GameRecord(provider="igdb", external_id="8", title="Unknown Game",
                       cover_url="https://images.igdb.com/x.jpg")  # fmt: skip
    release = import_record(other, switch, "pal")
    assert not release.cover
    assert release.cover_source == ""
    assert release.cover_url == release.work.cover.url


def test_cover_sources_failing(db: None, mario: Release, monkeypatch: pytest.MonkeyPatch) -> None:
    save("thegamesdb", enabled=True, secrets={"api_key": "k"})
    monkeypatch.setattr("httpx.get", router({}))
    # The page shows which source failed and why; the integrations page keeps it too.
    failed = covers.search(mario.work, TheGamesDBSource())
    assert failed.candidates == []
    assert "TheGamesDB" in failed.error
    assert config("thegamesdb").row.last_error == failed.error  # type: ignore[union-attr]
    with pytest.raises(ProviderError):
        TheGamesDBSource().test()
    monkeypatch.setattr(
        "httpx.get", router({"https://api.thegamesdb.net": lambda *a, **k: response(json=[1])})
    )
    with pytest.raises(ProviderError):
        TheGamesDBSource().covers("x")
    # An HTTP error names the URL, and that carries the key: only the status is kept.
    save("thegamesdb", enabled=True, secrets={"api_key": "secret-key"})
    monkeypatch.setattr(
        "httpx.get", router({"https://api.thegamesdb.net": lambda *a, **k: response(status=403)})
    )
    with pytest.raises(ProviderError, match=r"\(HTTP 403\)") as tgdb_error:
        TheGamesDBSource().covers("x")
    assert "secret-key" not in str(tgdb_error.value)
    save(
        "screenscraper",
        enabled=True,
        options={"user": "me"},
        secrets={"dev_id": "d", "dev_password": "p", "password": "pw"},
    )
    monkeypatch.setattr("httpx.get", router({}))
    with pytest.raises(ProviderError) as error:
        ScreenScraperSource().covers("x")
    assert "pw" not in str(error.value)
    monkeypatch.setattr(
        "httpx.get",
        router({"https://api.screenscraper.fr": lambda *a, **k: response(json={"x": 1})}),
    )
    with pytest.raises(ProviderError):
        ScreenScraperSource().covers("x")

    def slow(url: str, **kwargs: Any) -> httpx.Response:
        assert kwargs["timeout"].read == 20.0  # longer than the other sources
        raise httpx.ReadTimeout("slow")

    monkeypatch.setattr("httpx.get", slow)
    with pytest.raises(ProviderError, match="ScreenScraper"):
        ScreenScraperSource().covers("x")


def test_screenscraper_without_developer_credentials(
    db: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A plain user account is enough to try: developer fields are left out when empty.
    save("screenscraper", enabled=True, options={"user": "me"}, secrets={"password": "pw"})
    sent: dict[str, Any] = {}

    def answer(url: str, *args: Any, params: dict[str, str], **kwargs: Any) -> Any:
        sent.update(params)
        return response(json=SS)

    monkeypatch.setattr("httpx.get", router({"https://api.screenscraper.fr": answer}))
    assert ScreenScraperSource().covers("Super Mario Odyssey")
    assert "devid" not in sent
    assert sent["ssid"] == "me"

    # ScreenScraper's plain-text errors become readable messages.
    for status, text, expected in (
        (200, "Erreur de login : Vérifier vos identifiants développeur !", "developer"),
        (403, "Erreur de login : Vérifier les identifiants utilisateurs !", "user name"),
        (500, "boom", "HTTP 500"),
    ):
        monkeypatch.setattr(
            "httpx.get",
            router({
                "https://api.screenscraper.fr": lambda *a, s=status, t=text, **k: response(
                    status=s, content=t.encode(), ctype="text/html"
                )
            }),
        )  # fmt: skip
        with translation.override("en"), pytest.raises(ProviderError, match=expected):
            ScreenScraperSource().test()


def test_cover_for_one_copy(
    cover_sources: None, mario: Release, library: Library, api: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A copy can take a source cover as its own, leaving the catalog's cover alone.
    buffer = io.BytesIO()
    Image.new("RGB", (4, 6), "red").save(buffer, "PNG")
    real_png = buffer.getvalue()
    item = Item.objects.create(library=library, release=mario)
    found = api.get(f"/catalog/releases/{mario.pk}/cover-candidates", {"source": "thegamesdb"})
    token = found.json()["candidates"][0]["token"]
    path = f"/libraries/{library.pk}/items/{item.pk}/cover-from"
    # Not a valid image → refused.
    assert api.post(path, {"token": token}).status_code == 400
    monkeypatch.setattr(
        "httpx.get",
        router({"https://cdn.thegamesdb.net": lambda *a, **k: response(
            content=real_png, ctype="image/png"
        )}),
    )  # fmt: skip
    body = api.post(path, {"token": token}).json()
    assert body["has_cover_override"] is True
    assert body["cover_url"].startswith("/media/item-covers/")
    mario.refresh_from_db()
    assert not mario.cover
    # Viewers may not change a copy.
    other = Library.objects.create(name="Other", owner=User.objects.create(username="x"))
    foreign = Item.objects.create(library=other, release=mario)
    assert (
        api.post(
            f"/libraries/{other.pk}/items/{foreign.pk}/cover-from", {"token": token}
        ).status_code
        == 404
    )


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("As Dusk Falls: Special Edition", ["As Dusk Falls: Special Edition", "As Dusk Falls"]),
        ("Bloodborne Game of the Year Edition", ["Bloodborne Game of the Year Edition", "Bloodborne"]),
        ("The Last of Us Remastered", ["The Last of Us Remastered", "The Last of Us"]),
        ("Zelda (Limited Edition)", ["Zelda (Limited Edition)", "Zelda"]),
        ("Halo: The Master Chief Collection", ["Halo: The Master Chief Collection"]),
        ("Persona 5 Royal", ["Persona 5 Royal", "Persona 5"]),
    ],
)  # fmt: skip
def test_search_titles(title: str, expected: list[str]) -> None:
    assert covers.search_titles(title) == expected


def test_cover_search_falls_back_and_takes_a_query(
    db: None, mario: Release, api: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    save("thegamesdb", enabled=True, secrets={"api_key": "k"})
    mario.work.title = "Super Mario Odyssey: Special Edition"
    mario.work.save()
    asked: list[str] = []

    def answer(url: str, *args: Any, params: dict[str, str], **kwargs: Any) -> Any:
        asked.append(params["name"])
        return response(json=TGDB if params["name"] == "Super Mario Odyssey" else {"data": {}})

    monkeypatch.setattr("httpx.get", router({"https://api.thegamesdb.net": answer}))
    path = f"/catalog/releases/{mario.pk}/cover-candidates"
    assert len(api.get(path, {"source": "thegamesdb"}).json()["candidates"]) == 2
    assert asked == ["Super Mario Odyssey: Special Edition", "Super Mario Odyssey"]
    asked.clear()
    nothing = api.get(path, {"source": "thegamesdb", "q": "Something else"}).json()
    assert nothing == {"source": "thegamesdb", "candidates": [], "error": ""}
    assert asked == ["Something else"]


def test_cover_search_stops_at_the_deadline(
    mario: Release, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A slow source doesn't run past gunicorn's timeout: after the deadline no further
    title form is asked."""
    from apps.providers.sources.base import CoverRecord

    mario.work.title = "Super Mario Odyssey: Special Edition"
    clock = [0.0]
    asked: list[str] = []

    class Slow:
        name = "thegamesdb"
        hosts: tuple[str, ...] = ("example.invalid",)
        automatic = True

        def enabled(self) -> bool:
            return True

        def test(self) -> str:
            return ""

        def covers(self, title: str, platform_slug: str = "") -> list[CoverRecord]:
            asked.append(title)
            clock[0] += covers.DEADLINE + 1
            return []

    monkeypatch.setattr(covers, "monotonic", lambda: clock[0])
    assert covers.search(mario.work, Slow()).candidates == []
    assert asked == ["Super Mario Odyssey: Special Edition"]


def test_thegamesdb_knows_the_switch_2(db: None, monkeypatch: pytest.MonkeyPatch) -> None:
    """Without its platform a cover is listed unlabelled, and never picked for a release."""
    tgdb_routes(monkeypatch, tgdb_games((1, "Mario Kart World", 5021, 6, "600x900")))
    found = TheGamesDBSource().covers("Mario Kart World", "switch-2")
    assert [(c.platform, c.region) for c in found] == [("switch-2", "pal")]


def test_cover_from_a_pasted_address(
    db: None, mario: Release, library: Library, api: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A shop's photo of the box, cut to the box: as the release's cover (admins) or as
    one copy's own."""
    photo = Image.new("RGBA", (300, 200), (0, 0, 0, 0))
    photo.paste((200, 20, 20, 255), (100, 10, 220, 190))
    buffer = io.BytesIO()
    photo.save(buffer, "PNG")
    asked: list[str] = []

    def fetch(url: str, max_bytes: int) -> bytes:
        asked.append(url)
        return buffer.getvalue()

    monkeypatch.setattr(remote, "fetch", fetch)
    address = "https://shop.example/cover.png"
    body = api.post(f"/catalog/releases/{mario.pk}/cover-url", {"url": address}).json()
    assert body["cover_source"] == "link"
    mario.refresh_from_db()
    assert (mario.cover_width, mario.cover_height) == (120, 180)

    item = Item.objects.create(library=library, release=mario)
    path = f"/libraries/{library.pk}/items/{item.pk}/cover-url"
    copy = api.post(path, {"url": address, "trim": False}).json()
    assert copy["has_cover_override"] is True
    item.refresh_from_db()
    assert (item.cover_override_width, item.cover_override_height) == (300, 200)
    assert asked == [address, address]
    # Only loaded, for the editor: nothing is kept.
    loaded = api.post("/catalog/cover-load", {"url": address})
    assert (loaded.status_code, loaded["Content-Type"]) == (200, "image/png")
    with Image.open(io.BytesIO(loaded.content)) as picture:
        assert picture.size == (120, 180)
    # What the address serves isn't a picture.
    monkeypatch.setattr(remote, "fetch", lambda url, max_bytes: b"<html>")
    assert api.post(path, {"url": address}).status_code == 400


IGDB_COVERS = {
    "id": 7,
    "name": "Super Mario Odyssey",
    "cover": {"image_id": "world"},
    "game_localizations": [
        {"name": "オデッセイ", "region": {"identifier": "ja-JP"}, "cover": {"image_id": "japan"}},
        {"region": {"identifier": "EU"}, "cover": {"image_id": "europe"}},
        {"name": "오디세이", "region": {"identifier": "ko-KR"}},
    ],
}


@pytest.fixture
def igdb_covers(db: None, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """IGDB with one game's covers; the queries it gets."""
    save("igdb", enabled=True, secrets={"client_id": "id", "client_secret": "secret"})
    asked: list[str] = []

    def games(url: str, **kwargs: Any) -> httpx.Response:
        asked.append(kwargs["content"])
        return response(json=[] if "where id = 404;" in asked[-1] else [IGDB_COVERS])

    token = {"access_token": "t", "expires_in": 3600}
    monkeypatch.setattr(
        "httpx.post",
        router({"https://id.twitch.tv": lambda *a, **k: response(json=token),
                "https://api.igdb.com": games}),
    )  # fmt: skip
    monkeypatch.setattr(
        "httpx.get",
        router(
            {"https://images.igdb.com": lambda *a, **k: response(content=PNG, ctype="image/png")}
        ),
    )
    return asked


def test_igdb_covers(igdb_covers: list[str], mario: Release) -> None:
    """The general cover and those of the regions that have one."""
    found = IGDBSource().covers("Mario")
    assert [(c.title, c.region) for c in found] == [
        ("Super Mario Odyssey", ""),
        ("オデッセイ", "jp"),
        ("Super Mario Odyssey", "pal"),
    ]
    assert found[0].url.endswith("/world.jpg")
    assert IGDBSource().covers_of("x") == []
    # A linked game is looked up; a typed title, or a link that leads nowhere, is searched.
    igdb_covers.clear()
    work = mario.work
    work.external_ids = {"igdb": "7"}
    assert len(covers.search(work, IGDBSource()).candidates) == 3
    covers.search(work, IGDBSource(), "Luigi")
    work.external_ids = {"igdb": "404"}
    covers.search(work, IGDBSource())
    assert [q.split(";")[0].split(" ")[0] for q in igdb_covers] == [
        "fields", "search", "fields", "search",
    ]  # fmt: skip


def test_game_cover_from_igdb(
    igdb_covers: list[str], mario: Release, api: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    listed = {p["name"]: p["covers"] for p in api.get("/lookup/providers").json()}
    assert (listed["igdb"], listed["thegamesdb"], listed["wikipedia"]) == (True, False, False)
    path = f"/catalog/works/{mario.work_id}"
    assert api.get(f"{path}/cover-candidates", {"source": "thegamesdb"}).status_code == 404
    answer = api.get(f"{path}/cover-candidates", {"source": "igdb"}).json()
    token = answer["candidates"][0]["token"]
    assert api.post(f"{path}/cover-from", {"token": token}).json()["has_cover"] is True
    mario.refresh_from_db()
    assert mario.work.cover
    assert not mario.cover

    picture = io.BytesIO()
    Image.new("RGB", (30, 40), "red").save(picture, "PNG")
    monkeypatch.setattr(remote, "fetch", lambda url, max_bytes: picture.getvalue())
    before = mario.work.cover.name
    taken = api.post(f"{path}/cover-url", {"url": "https://shop.example/x.png", "trim": False})
    assert taken.status_code == 200
    mario.work.refresh_from_db()
    assert mario.work.cover.name != before
