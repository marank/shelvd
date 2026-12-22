"""How long a game takes: entered by hand, else what was once read from HowLongToBeat,
else the metadata source's own times – one source's as a whole."""

from typing import Any

from apps.catalog.models import WorkFact
from apps.collection.models import Item


def test_the_first_source_that_knows_counts(api: Any, stocked: dict[str, Item]) -> None:
    zelda, sonic = stocked["zelda"], stocked["sonic"]
    work = zelda.release.work
    path = f"/libraries/{zelda.library_id}/items"

    def shown() -> Any:
        return api.get(f"/catalog/releases/{zelda.release_id}").json()["play_times"]

    def titles(**query: str) -> list[str]:
        return [item["title"] for item in api.get(path, query).json()["items"]]

    assert shown() is None
    # A fact without times is no source of them.
    WorkFact.objects.create(work=work, source="igdb", values={"score": 90})
    assert shown() is None
    WorkFact.objects.filter(work=work, source="igdb").update(values={"main": 40, "extra": 90})
    assert shown() == {"source": "igdb", "main": 40.0, "extra": 90.0, "complete": None}
    # What was read from HowLongToBeat goes before – with all of its times, not mixed.
    WorkFact.objects.create(work=work, source="hltb", values={"main": 50, "complete": 190})
    assert shown() == {"source": "hltb", "main": 50.0, "extra": None, "complete": 190.0}
    WorkFact.objects.create(work=sonic.release.work, source="igdb", values={"main": 6})
    assert titles(sort="-game.time_main")[:2] == [
        zelda.release.work.title,
        sonic.release.work.title,
    ]
    assert titles(where="game.time_main<=10") == [sonic.release.work.title]
    assert titles(where="game.time_extra?") == []

    # An admin's own figures go before everything.
    entered = {"main": 45.5, "extra": 0, "complete": None}
    saved = api.patch(f"/editor/{work.pk}", {"work": {"play_times": entered}})
    assert saved.status_code == 204, saved.content
    assert shown() == {"source": "manual", "main": 45.5, "extra": None, "complete": None}
    assert api.get(f"/catalog/works/{work.pk}").json()["play_times"]["main"] == 45.5
    assert titles(where="game.time_main>=45", sort="game.title") == [work.title]
    # Other changes leave them alone; emptied, the sources count again.
    api.patch(f"/editor/{work.pk}", {"work": {"summary": "A game."}})
    assert shown()["source"] == "manual"
    api.patch(f"/editor/{work.pk}", {"work": {"play_times": {}}})
    assert shown()["source"] == "hltb"
    assert not WorkFact.objects.filter(work=work, source="manual").exists()
    assert api.get(f"/catalog/works/{work.pk}").json()["play_times"] == {
        "source": "manual",
        "main": None,
        "extra": None,
        "complete": None,
    }


def test_only_who_keeps_the_catalog_enters_them(other_api: Any, stocked: dict[str, Item]) -> None:
    work = stocked["zelda"].release.work
    refused = other_api.patch(f"/editor/{work.pk}", {"work": {"play_times": {"main": 1}}})
    assert refused.status_code == 403
    assert not WorkFact.objects.exists()
