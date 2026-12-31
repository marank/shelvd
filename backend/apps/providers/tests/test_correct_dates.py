"""Dates IGDB only knows roughly that were stored as an exact day."""

from collections.abc import Callable
from datetime import date
from io import StringIO
from typing import Any

import pytest
from django.core.cache import cache
from django.core.management import CommandError, call_command

from apps.catalog.models import Platform, Release
from apps.providers.services.integrations import save

from .fakes import response, router

END_OF_2027, MAY_2027 = 1830211200, 1809129600


def game(external_id: int, stamp: int, date_format: int) -> dict[str, Any]:
    entry = {"platform": 130, "release_region": 8, "date": stamp, "date_format": date_format}
    return {
        "id": external_id,
        "name": f"Game {external_id}",
        "first_release_date": stamp,
        "platforms": [{"id": 130, "name": "Nintendo Switch"}],
        "release_dates": [entry],
    }


def run(*args: str) -> str:
    out = StringIO()
    call_command("correct_dates", *args, stdout=out)
    return out.getvalue()


@pytest.fixture
def asked(db: None, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    save("igdb", enabled=True, secrets={"client_id": "id", "client_secret": "secret"})
    cache.clear()
    queries: list[str] = []
    games = [game(1, END_OF_2027, 2), game(2, MAY_2027, 1), game(3, END_OF_2027, 0)]

    def answer(url: str, content: str = "", **kwargs: Any) -> Any:
        queries.append(content)
        return response(json=games)

    monkeypatch.setattr(
        "httpx.post",
        router(
            {
                "https://id.twitch.tv": lambda *a, **k: response(json={"access_token": "t"}),
                "https://api.igdb.com": answer,
            }
        ),
    )
    return queries


def test_only_the_stand_in_day_is_corrected(
    asked: list[str], make_release: Callable[..., Release], switch: Platform, nds: Platform
) -> None:
    def stored(title: str, external_id: int, day: date) -> Release:
        release = make_release(title, switch, region="world")
        release.work.external_ids = {"igdb": str(external_id)}
        release.work.first_release_date = release.release_date = day
        release.work.save()
        release.save()
        return release

    def dates(release: Release) -> list[tuple[str, str]]:
        release = Release.objects.select_related("work").get(pk=release.pk)
        work = release.work
        return [
            (str(work.first_release_date), work.first_release_precision),
            (str(release.release_date), release.release_precision),
        ]

    end = date(2027, 12, 31)
    year, month = stored("Year", 1, end), stored("Month", 2, date(2027, 5, 1))
    exact, by_hand = stored("Exact", 3, end), stored("By hand", 1, date(2027, 6, 3))
    unknown = stored("Gone", 4, end)
    Release.objects.create(work=year.work, platform=nds, release_date=end)

    report = run()
    assert len(asked) == 1
    assert "[work] Year: 2027-12-31 → 2027-01-01 (year)" in report
    assert "[release] Month (Nintendo Switch, world): 2027-05-01 → 2027-05-01 (month)" in report
    assert "4 dates would be corrected" in report
    assert dates(year) == [("2027-12-31", "day")] * 2

    assert "4 dates corrected" in run("--apply")
    assert dates(year) == [("2027-01-01", "year")] * 2
    assert dates(month) == [("2027-05-01", "month")] * 2
    assert dates(exact) == dates(unknown) == [("2027-12-31", "day")] * 2
    assert dates(by_hand) == [("2027-06-03", "day")] * 2
    assert "0 dates corrected" in run("--apply")


def test_without_the_source(db: None, monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(CommandError, match="switched off"):
        run()
    save("igdb", enabled=True, secrets={"client_id": "id", "client_secret": "secret"})
    cache.clear()
    monkeypatch.setattr("httpx.post", router({}))
    assert "0 dates" in run()  # nothing matched, nobody asked


def test_the_source_does_not_answer(
    asked: list[str],
    monkeypatch: pytest.MonkeyPatch,
    make_release: Callable[..., Release],
    switch: Platform,
) -> None:
    work = make_release("Year", switch).work
    work.external_ids = {"igdb": "1"}
    work.save()
    monkeypatch.setattr("httpx.post", router({}))
    with pytest.raises(CommandError, match="failed"):
        run()
