"""Descriptions kept once per language: of games, libraries and lists."""

import importlib
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any

import pytest
from django.utils.translation import override

from apps.catalog.models import Platform, Release, Work
from apps.collection.models import Library
from apps.core.services.language import description_for


def test_a_game_has_a_description_per_language(
    api: Any, make_release: Callable[..., Release], switch: Platform
) -> None:
    release = make_release("Zelda", switch)
    path = f"/catalog/works/{release.work_id}"
    api.patch(path, {"summaries": {"de": " Link wacht auf. ", "en": "Link wakes up."}})
    work = Work.objects.get(pk=release.work_id)
    assert work.summaries == {"de": "Link wacht auf.", "en": "Link wakes up."}
    with override("en"):
        assert (work.summary, work.summary_language) == ("Link wakes up.", "en")
    with override("de"):
        assert work.summary == "Link wacht auf."

    # A language left out stays, an empty text goes; then the other one is shown.
    body = api.patch(path, {"summaries": {"de": ""}}).json()
    assert body["summaries"] == {"en": "Link wakes up."}
    assert (body["summary"], body["summary_language"]) == ("Link wakes up.", "en")
    shown = api.get(f"/catalog/releases/{release.pk}").json()
    assert (shown["summary"], shown["summary_language"]) == ("Link wakes up.", "en")
    assert api.patch(path, {"summaries": {"no language": "?"}}).status_code == 400


def test_entered_by_hand_with_both(api: Any, library: Library, switch: Platform) -> None:
    made = api.post(
        "/catalog/releases",
        {
            "title": "Homebrew",
            "platform_id": str(switch.pk),
            "summaries": {"de": "Selbst gebaut.", "en": ""},
        },
    ).json()
    assert Work.objects.get(pk=made["work_id"]).summaries == {"de": "Selbst gebaut."}


@pytest.mark.parametrize("kind", ["libraries", "lists"])
def test_libraries_and_lists(api: Any, anon_api: Any, kind: str) -> None:
    texts = {"de": "Alles.", "en": "Everything."}
    made = api.post(f"/{kind}", {"name": "Mine", "descriptions": texts}).json()
    assert made["descriptions"] == texts
    assert made["description"] in texts.values()
    path = f"/{kind}/{made['id']}"
    changed = api.patch(path, {"descriptions": {"en": ""}}).json()
    assert (changed["description"], changed["descriptions"]) == ("Alles.", {"de": "Alles."})
    assert changed["name"] == "Mine"
    assert api.patch(path, {"descriptions": {"no language": "?"}}).status_code == 400
    token = api.post(f"{path}/public-link").json()["public_token"]
    assert anon_api.get(f"/public/{kind}/{token}").json()["description"] == "Alles."


@pytest.mark.parametrize(
    ("text", "language"),
    [
        ("Ein Spiel über die Zeit und den Mut.", "de"),
        ("A game about the time and your courage.", "en"),
        ("The end.\n\nQuelle: Wikipedia, CC BY-SA 4.0", "de"),
        ("Das Ende.\n\nSource: Wikipedia, CC BY-SA 4.0", "en"),
        ("Tetris", "de"),  # nothing to tell by: the site's
    ],
)
def test_the_migration_tells_the_language(text: str, language: str) -> None:
    migration = importlib.import_module("apps.catalog.migrations.0030_summaries_and_videos")
    assert migration.language_of(text) == language


def test_open_proposals_are_carried_over() -> None:
    migration = importlib.import_module("apps.assistant.migrations.0006_changeset_summaries")
    saved: list[Any] = []
    proposal = SimpleNamespace(
        entries=[{"set": {"summary": ["x"]}}, {"add": {}}], save=lambda **kw: saved.append(kw)
    )
    found = SimpleNamespace(filter=lambda **kw: SimpleNamespace(order_by=lambda *a: [proposal]))
    model = SimpleNamespace(objects=found)
    migration.forwards(SimpleNamespace(get_model=lambda *a: model), None)
    assert proposal.entries == [{"set": {"summary_de": ["x"]}}, {"add": {}}]
    assert len(saved) == 1


def test_without_any_text() -> None:
    assert description_for({}) == ("", "")
    assert description_for({"fr": "Tout."}, "en-GB") == ("Tout.", "fr")


def test_any_language_is_fine(api: Any) -> None:
    made = api.post("/libraries", {"name": "Mine", "descriptions": {"FR": "Une.", "pt-br": "Uma."}})
    assert made.json()["descriptions"] == {"fr": "Une.", "pt-BR": "Uma."}


def test_a_regional_text_stands_in_for_its_language() -> None:
    texts = {"en": "Colour", "pt-BR": "Cor", "fr": "Couleur"}
    assert description_for(texts, "pt") == ("Cor", "pt-BR")
    assert description_for({**texts, "pt": "Côr"}, "pt") == ("Côr", "pt")
    assert description_for({"fr": "Couleur"}, "ja") == ("Couleur", "fr")
    assert description_for({"fr": ""}, "fr") == ("", "")
