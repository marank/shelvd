from collections.abc import Callable
from datetime import timedelta
from typing import Any

import httpx
import pytest
from django.core.cache import cache
from django.core.management import CommandError, call_command
from django.utils import timezone

from apps.catalog.models import Platform, Release, WorkFact
from apps.collection.models import Item, Library
from apps.providers.models import Integration
from apps.providers.services import scheduler, updates
from apps.providers.services.importer import store_play_times
from apps.providers.services.integrations import config, save
from apps.providers.sources.igdb import IGDBSource

from .fakes import response, router

RATED = {
    "id": 1,
    "name": "Rated",
    "url": "https://www.igdb.com/games/rated",
    "aggregated_rating": 84.26,
    "aggregated_rating_count": 12,
    "rating": 80.12,
    "videos": [{"video_id": "aaaaaaaaaa1", "name": "Launch Trailer"}],
}
# Two critics are no average.
UNRATED = {"id": 2, "name": "Unrated", "aggregated_rating": 100.0, "aggregated_rating_count": 2}


@pytest.fixture
def asked(db: None, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    save("igdb", enabled=True, secrets={"client_id": "id", "client_secret": "secret"})
    cache.clear()
    queries: list[str] = []

    def games(url: str, content: str = "", **kwargs: Any) -> httpx.Response:
        queries.append(content)
        if "boom" in queries[0]:
            return response(500, json={})
        if url.endswith("/game_time_to_beats"):
            # Players send these in: one person's figure is none.
            return response(
                json=[
                    {"game_id": 2, "hastily": 36000, "completely": 0, "count": 5},
                    {"game_id": 1, "hastily": 3600000, "count": 1},
                ]
            )
        return response(json=[RATED, UNRATED])

    monkeypatch.setattr(
        "httpx.post",
        router(
            {
                "https://id.twitch.tv": lambda *a, **k: response(json={"access_token": "t"}),
                "https://api.igdb.com": games,
            }
        ),
    )
    return queries


def test_a_matched_game_brings_its_scores(
    asked: list[str], make_release: Callable[..., Release], switch: Platform
) -> None:
    record = IGDBSource().get_all("1")[0]
    assert record.scores == {"score": 84.3, "critics": 12, "user_score": 80.1}
    assert "aggregated_rating" in asked[0]
    # Stored with the source's play times, as one fact of the game.
    work = make_release("Rated", switch).work
    store_play_times(work, record)
    assert WorkFact.objects.get(work=work, source="igdb").values == {
        "main": 10.0,
        "score": 84.3,
        "critics": 12,
        "user_score": 80.1,
    }


def test_scores_of_every_matched_game(
    asked: list[str],
    api: Any,
    library: Library,
    make_release: Callable[..., Release],
    switch: Platform,
) -> None:
    rated, unrated, unmatched = (make_release(t, switch) for t in ("Rated", "Unrated", "Other"))
    for release, igdb_id in ((rated, "1"), (unrated, "2")):
        release.work.external_ids = {"igdb": igdb_id}
        release.work.save()
        Item.objects.create(library=library, release=release)
    Item.objects.create(library=library, release=unmatched)
    WorkFact.objects.create(
        work=rated.work, source="igdb", values={"main": 10.0, "score": 1.0}, url="kept"
    )

    assert updates.refresh_games() == 2
    assert len(asked) == 2  # one request for all of them, and one for their times
    assert "where id = (1,2)" in asked[0]
    # Trailers come along in the same request.
    assert "videos.video_id" in asked[0]
    assert [v.name for v in rated.work.videos.all()] == ["Launch Trailer"]
    assert "where game_id = (1,2)" in asked[1]
    fact = WorkFact.objects.get(work=rated.work, source="igdb")
    # A time the source doesn't stand by any more goes, like a score would.
    assert fact.values == {"score": 84.3, "critics": 12, "user_score": 80.1}
    assert fact.url == "kept"
    made = WorkFact.objects.get(work=unrated.work, source="igdb")
    assert (made.values, made.external_id, made.status) == (
        {"main": 10.0},
        "2",
        WorkFact.Status.OK,
    )
    assert not WorkFact.objects.filter(work=unmatched.work).exists()

    # The critics' score of a copy is OpenCritic's, else this one.
    path = f"/libraries/{library.pk}/items"

    def titles(**query: str) -> list[str]:
        return [i["title"] for i in api.get(path, query).json()["items"]]

    assert titles(where="game.critic_score>=80") == ["Rated"]
    assert titles(sort="-game.critic_score")[0] == "Rated"
    WorkFact.objects.create(work=rated.work, source="opencritic", values={"score": 70})
    assert titles(where="game.critic_score>=80") == []


def test_scores_once_a_week_and_by_hand(asked: list[str]) -> None:
    assert scheduler.run_due() == {"igdb": 0}
    assert scheduler.run_due() == {}
    Integration.objects.filter(key="igdb").update(last_run_at=timezone.now() - timedelta(days=8))
    assert updates.refresh_due() == {"igdb": 0}
    call_command("refresh_games")
    save("igdb", enabled=False)
    assert updates.refresh_games() == 0
    assert updates.refresh_due() == {}
    with pytest.raises(CommandError):
        call_command("refresh_games")


def test_a_failing_source_keeps_what_is_there(
    asked: list[str], make_release: Callable[..., Release], switch: Platform
) -> None:
    work = make_release("Rated", switch).work
    work.external_ids = {"igdb": "1"}
    work.save()
    asked.append("boom")
    assert updates.refresh_games() == 0
    assert config("igdb").row is not None
    assert Integration.objects.get(key="igdb").last_error
    assert not WorkFact.objects.filter(work=work).exists()
    assert IGDBSource().updates(["x"]) == {}
