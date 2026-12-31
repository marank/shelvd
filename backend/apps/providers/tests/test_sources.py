from datetime import datetime
from typing import Any

import httpx
import pytest
from django.core.cache import cache

from apps.providers.services.integrations import save
from apps.providers.sources import ProviderError
from apps.providers.sources.igdb import IGDBSource

from .fakes import IGDB_GAME, response, router


@pytest.fixture
def igdb(db: None, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    save("igdb", enabled=True, secrets={"client_id": "id", "client_secret": "secret"})
    cache.clear()
    bodies: list[str] = []

    def games(url: str, content: str = "", **kwargs: Any) -> httpx.Response:
        bodies.append(content)
        return response(json=[IGDB_GAME] if "26758" in content or "search" in content else [])

    monkeypatch.setattr(
        "httpx.post",
        router(
            {
                "https://id.twitch.tv": lambda *a, **k: response(
                    json={"access_token": "t", "expires_in": 100}
                ),
                "https://api.igdb.com": games,
            }
        ),
    )
    return bodies


def test_igdb_search_and_get(igdb: list[str]) -> None:
    source = IGDBSource()
    records = source.search('Mario "Odyssey"', "130")
    assert len(records) == 1
    record = records[0]
    assert record.title == "Super Mario Odyssey"
    assert record.region == "pal"  # the European date wins
    assert record.publisher == "Nintendo"
    assert record.developers == ["Nintendo EPD"]
    assert record.cover_url.endswith("/co1mxf.jpg")
    assert record.release_date is not None
    assert record.release_date.year == 2017
    assert 'search "Mario \\"Odyssey\\""' in igdb[0]
    assert "platforms = (130)" in igdb[0]
    assert len(source.search("Mario")) == 2  # one record per platform
    assert source.get("26758", "130") == record
    assert source.get("1") is None


def test_igdb_credentials_not_in_url(db: None, monkeypatch: pytest.MonkeyPatch) -> None:
    save("igdb", enabled=True, secrets={"client_id": "id", "client_secret": "secret"})
    cache.clear()
    calls: list[tuple[str, dict[str, Any]]] = []

    def token(url: str, **kwargs: Any) -> httpx.Response:
        calls.append((url, kwargs))
        return response(json={"access_token": "t"})

    monkeypatch.setattr("httpx.post", router({"https://id.twitch.tv": token}))
    IGDBSource()._token()
    url, kwargs = calls[0]
    assert "secret" not in url
    assert "params" not in kwargs
    assert kwargs["data"]["client_secret"] == "secret"


def test_igdb_errors(db: None, monkeypatch: pytest.MonkeyPatch) -> None:
    save("igdb", enabled=True, secrets={"client_id": "id", "client_secret": "secret"})
    cache.clear()
    monkeypatch.setattr("httpx.post", router({}))
    with pytest.raises(ProviderError):
        IGDBSource().search("x")
    cache.set("providers:igdb:token:id", "stale")
    monkeypatch.setattr(
        "httpx.post", router({"https://api.igdb.com": lambda *a, **k: response(401, json={})})
    )
    with pytest.raises(ProviderError):
        IGDBSource().search("x")
    assert cache.get("providers:igdb:token:id") is None
    cache.set("providers:igdb:token:id", "t")
    monkeypatch.setattr(
        "httpx.post", router({"https://api.igdb.com": lambda *a, **k: response(json={"x": 1})})
    )
    with pytest.raises(ProviderError):
        IGDBSource().search("x")


def test_igdb_precision_and_regions(igdb: list[str]) -> None:
    game = {
        "id": 2,
        "name": "Soon",
        "platforms": [{"id": 130, "name": "Nintendo Switch"}],
        "release_dates": [
            {"platform": 130, "date": 4102444800, "release_region": 1, "date_format": 5},
            {"platform": 130, "release_region": 5, "date_format": 7},
            {"platform": 130, "date": 4102444800, "release_region": 1, "date_format": 0},
        ],
    }
    record = IGDBSource()._records(game, None)[0]
    assert record.release_precision == "quarter"
    assert record.regional_dates["jp"] == (None, "tba")
    assert record.regional_dates["pal"][1] == "quarter"
    only_tba = {**game, "release_dates": [{"platform": 130, "release_region": 2, "date_format": 7}]}
    tba = IGDBSource()._records(only_tba, None)[0]
    assert (tba.release_precision, tba.release_date, tba.region) == ("tba", None, "na")


@pytest.mark.parametrize(
    ("date_format", "day", "expected"),
    [
        (0, "2027-05-20", ("2027-05-20", "day")),
        (1, "2027-05-01", ("2027-05-01", "month")),
        (2, "2027-12-31", ("2027-01-01", "year")),
        (3, "2027-03-31", ("2027-01-01", "quarter")),
        (4, "2027-06-30", ("2027-04-01", "quarter")),
        (5, "2027-09-30", ("2027-07-01", "quarter")),
        (6, "2027-12-31", ("2027-10-01", "quarter")),
        (7, None, ("None", "tba")),
    ],
)
def test_igdb_date_formats(
    igdb: list[str], date_format: int, day: str | None, expected: tuple[str, str]
) -> None:
    """IGDB dates a quarter or year by its last day, the catalog by its first."""
    entry: dict[str, Any] = {"platform": 130, "release_region": 8, "date_format": date_format}
    if day:
        entry["date"] = int(datetime.fromisoformat(f"{day}T00:00:00+00:00").timestamp())
    game = {
        "id": 3,
        "name": "Later",
        "platforms": [{"id": 130, "name": "Nintendo Switch"}],
        "release_dates": [entry],
    }
    record = IGDBSource()._records(game, None)[0]
    assert (str(record.release_date), record.release_precision) == expected
    released, precision = record.regional_dates["world"]
    assert (str(released), precision) == expected


def test_igdb_first_release_is_as_exact_as_its_entry(igdb: list[str]) -> None:
    end_of_year = 1830211200  # 2027-12-31
    entry = {"platform": 130, "release_region": 8, "date": end_of_year, "date_format": 2}
    game: dict[str, Any] = {
        "id": 4,
        "name": "Later",
        "first_release_date": end_of_year,
        "platforms": [{"id": 130, "name": "Nintendo Switch"}],
        "release_dates": [entry],
    }

    def first(**changed: Any) -> tuple[str, str]:
        record = IGDBSource()._records({**game, **changed}, None)[0]
        return str(record.first_release_date), record.first_release_precision

    assert first() == ("2027-01-01", "year")
    # Of several for that day the most exact.
    assert first(release_dates=[entry, {**entry, "date_format": 6}]) == ("2027-10-01", "quarter")
    assert first(release_dates=[entry, {**entry, "date_format": 0}]) == ("2027-12-31", "day")
    # From nowhere: the day it is.
    assert first(release_dates=[]) == ("2027-12-31", "day")
    announced = {"platform": 130, "release_region": 8, "date_format": 7}
    assert first(first_release_date=None, release_dates=[announced]) == ("None", "tba")
    assert first(first_release_date=None, release_dates=[]) == ("None", "day")


def test_igdb_asks_for_the_date_format(igdb: list[str]) -> None:
    IGDBSource().search("Mario")
    assert "release_dates.date_format" in igdb[0]


def test_igdb_europe_wins_over_australia(db: None) -> None:
    """Australia (region 3) often gets PAL games months before Europe (region 1): the shelf
    is European, so PAL is Europe's date (Professor Layton: AU April, EU November 2008)."""
    game = {
        "id": 1397,
        "name": "Professor Layton and the Curious Village",
        "platforms": [{"id": 20, "name": "Nintendo DS"}],
        "release_dates": [
            {"platform": 20, "date": 1171497600, "release_region": 5},  # JP 2007-02-15
            {"platform": 20, "date": 1207785600, "release_region": 3},  # AU 2008-04-10
            {"platform": 20, "date": 1226016000, "release_region": 1},  # EU 2008-11-07
        ],
    }
    record = IGDBSource()._records(game, None)[0]
    assert record.region == "pal"
    assert record.release_date
    assert record.release_date.isoformat() == "2008-11-07"
    assert record.regional_dates["pal"][0].isoformat() == "2008-11-07"  # type: ignore[union-attr]
    assert record.regional_dates["jp"][0].isoformat() == "2007-02-15"  # type: ignore[union-attr]


def test_igdb_dates_are_the_release_not_early_access(db: None) -> None:
    early, out = 1742774400, 1743033600  # 24 and 27 March 2025
    game = {
        "id": 1,
        "name": "Celeste",
        "first_release_date": early,
        "platforms": [{"id": 130, "name": "Switch"}, {"id": 6, "name": "PC"}],
        "release_dates": [
            {"platform": 130, "date": early, "release_region": 8, "status": 34},
            {"platform": 130, "date": out, "release_region": 8, "status": 6},
            # Nothing else is known for this one: better than no date.
            {"platform": 6, "date": early, "release_region": 8, "status": 34},
        ],
    }
    switch, pc = IGDBSource()._records(game, None)
    assert str(switch.release_date) == "2025-03-27"
    assert str(switch.regional_dates["world"][0]) == "2025-03-27"
    assert str(pc.release_date) == "2025-03-24"
    del game["release_dates"][2]  # type: ignore[attr-defined]
    assert str(IGDBSource()._records(game, None)[0].first_release_date) == "2025-03-27"
