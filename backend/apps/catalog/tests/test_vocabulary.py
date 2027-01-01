"""Genres by any of their names, fixed values by key, and the age a rating says."""

from collections.abc import Callable
from typing import Any

import pytest

from apps.catalog.models import Genre, Platform, Release
from apps.catalog.models.ages import minimum_age
from apps.catalog.services import terms
from apps.catalog.vocabulary import GAME_MODES, LANGUAGES, key_of, language_keys


@pytest.mark.parametrize(
    ("rating", "age"),
    [
        ("USK 12", 12), ("PEGI 16", 16), ("7+", 7), ("18", 18), ("Everyone", 0),
        ("Everyone 10+", 10), ("ESRB T", 13), ("Mature", 17), ("CERO - A", 0), ("CERO D", 17),
        ("USK 0", 0), ("", None), ("Rating pending", None), ("2000", None), ("12 or 16", None),
    ],
)  # fmt: skip
def test_the_age_a_rating_says(rating: str, age: int | None) -> None:
    assert minimum_age(rating) == age


def test_keys_of_names() -> None:
    assert key_of(GAME_MODES, " co-operative ") == "coop"
    assert key_of(LANGUAGES, "PT-br") == "pt-BR"
    assert key_of(LANGUAGES, "Klingon") == "Klingon"
    both = language_keys({"German": ["audio"], "de": ["audio", "subtitles"], "French": []})
    assert both == {"de": ["audio", "subtitles"]}


def test_a_genre_goes_by_many_names(api: Any) -> None:
    rpg = terms.by_names(Genre, ["RPG", "Rollenspiel", "role-playing (rpg)"])
    assert [genre.name for genre in rpg] == ["Role-playing game"]
    found = api.get("/catalog/genres", {"q": "rollen"}).json()
    assert [genre["name"] for genre in found] == ["Rollenspiel"]
    path = f"/catalog/genres/{rpg[0].pk}"
    saved = api.patch(path, {"genre": {"names": {"de": "RPG "}, "aliases": ["Rollenspiel", ""]}})
    assert saved.json()["name"] == "RPG"
    assert saved.json()["genre"] == {
        "name": "Role-playing game", "names": {"de": "RPG"}, "aliases": ["Rollenspiel"],
    }  # fmt: skip


def test_two_genres_never_share_a_name(api: Any) -> None:
    rpg, puzzle = terms.by_names(Genre, ["RPG", "Puzzle"])
    path = f"/catalog/genres/{puzzle.pk}"
    assert api.patch(path, {"genre": {"aliases": ["rollenspiel"]}}).status_code == 409
    assert api.patch(path, {"name": "Rollenspiel"}).status_code == 409
    assert api.patch(path, {"genre": {"aliases": ["x" * 101]}}).status_code == 400
    assert api.patch(path, {"series": {}}).status_code == 400
    terms.merge(puzzle, rpg)
    assert terms.by_name(Genre, "puzzle") == rpg


def test_age_sorts_and_groups(api: Any, library: Any, stocked: dict[str, Any]) -> None:
    for name, rating in (("mk8", "USK 12"), ("zelda", "7+")):
        release = stocked[name].release
        release.age_rating = rating
        release.save(update_fields=["age_rating"])
    found = api.get(f"/libraries/{library.pk}/tree", {"group_by": "release.minimum_age"}).json()
    assert [node["label"] for node in found["nodes"]][:2] == ["7", "12"]


def test_platform_and_game_are_of_one_kind(
    api: Any, make_release: Callable[..., Release], switch: Platform
) -> None:
    amiibo = Platform.objects.get(slug="amiibo")
    game = make_release("Mario", switch)
    refused = api.patch(f"/catalog/releases/{game.pk}", {"platform_id": str(amiibo.pk)})
    assert refused.status_code == 400
    game.refresh_from_db()
    assert game.platform == switch
    assert api.patch(f"/catalog/works/{game.work_id}", {"media_type": "toy"}).status_code == 400
    both = {
        "work": {"media_type": "toy"},
        "releases": [{"id": str(game.pk), "platform_id": str(amiibo.pk)}],
    }
    assert api.patch(f"/editor/{game.work_id}", both).status_code == 200
    new = {"title": "Mario", "work_id": str(game.work_id), "platform_id": str(switch.pk)}
    assert api.post("/catalog/releases", new).status_code == 400
