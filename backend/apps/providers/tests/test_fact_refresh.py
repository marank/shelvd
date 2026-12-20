from collections.abc import Callable
from datetime import timedelta
from typing import Any

import httpx
import pytest
from django.utils import timezone

from apps.catalog.models import Platform, Release, WorkFact
from apps.providers.services import facts
from apps.providers.services.integrations import save

from .fakes import response, router


@pytest.fixture
def mario(make_release: Callable[..., Release], switch: Platform) -> Release:
    return make_release("Super Mario Odyssey", switch)


def test_a_matched_game_is_refreshed_by_its_id(
    db: None, monkeypatch: pytest.MonkeyPatch, mario: Release
) -> None:
    """OpenCritic's search brings no scores, so each one costs a request of the key's quota:
    a game that is matched is fetched by its id, without searching again."""
    save("opencritic", enabled=True, secrets={"rapidapi_key": "key"})
    asked: list[str] = []
    known = {"4504"}

    def handler(url: str, **kwargs: Any) -> httpx.Response:
        path = url.split("rapidapi.com")[1]
        asked.append(path)
        if path == "/game/search":
            return response(json=[{"id": 4504, "name": "Super Mario Odyssey"}])
        if path.removeprefix("/game/") in known:
            return response(json={"id": 4504, "name": "Super Mario Odyssey", "topCriticScore": 97})
        return response(404, json={})

    monkeypatch.setattr("httpx.get", router({"https://opencritic-api.p.rapidapi.com": handler}))

    def stale() -> None:
        WorkFact.objects.update(fetched_at=timezone.now() - timedelta(days=31))
        asked.clear()

    work = mario.work
    assert facts.refresh(work, "opencritic") is not None
    assert asked == ["/game/search", "/game/4504"]
    # Outdated: one request.
    stale()
    fact = facts.refresh(work, "opencritic")
    assert fact is not None
    assert (asked, fact.values) == (["/game/4504"], {"score": 97.0})
    # Asked for by hand, the match is looked for again.
    asked.clear()
    assert facts.refresh(work, "opencritic", force=True) is not None
    assert asked == ["/game/search", "/game/4504"]
    # An entry that is gone is searched for again, and what is found counts.
    WorkFact.objects.update(external_id="9")
    stale()
    fact = facts.refresh(work, "opencritic")
    assert fact is not None
    assert asked == ["/game/9", "/game/search", "/game/4504"]
    assert (fact.external_id, fact.status) == ("4504", WorkFact.Status.OK)
    # A match someone chose is never searched for, even when it is gone.
    WorkFact.objects.update(external_id="9", pinned=True)
    stale()
    fact = facts.refresh(work, "opencritic")
    assert fact is not None
    assert (asked, fact.status) == (["/game/9"], WorkFact.Status.MISSING)
