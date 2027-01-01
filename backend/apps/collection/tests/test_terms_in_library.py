"""Companies, genres, series, franchises and platforms as a library sees them."""

from collections.abc import Callable
from typing import Any

from apps.catalog.models import Company, Franchise, Genre, Platform, Release, Series
from apps.collection.models import Item, Library


def _names(rows: list[dict[str, Any]]) -> dict[str, int]:
    return {row["name"]: row["uses"] if "uses" in row else row["game_count"] for row in rows}


def test_overviews_list_what_the_copies_have(
    api: Any, library: Library, stocked: dict[str, Item], switch: Platform, nds: Platform
) -> None:
    Genre.objects.create(name="Unused")
    zelda = stocked["zelda"]
    zelda.release.developers.add(Company.objects.get(name="Nintendo"))
    Item.objects.create(library=library, release=zelda.release)
    asked = {"library": library.pk}

    # Two copies of one game count twice, a company named twice on one copy once.
    companies = _names(api.get("/catalog/companies", asked).json())
    assert companies == {"Nintendo": 3, "Nintendo EPD": 2, "Sega": 1}
    genres = _names(api.get("/catalog/genres", asked).json())
    assert genres == {"Adventure": 2, "Platformer": 1, "RPG": 2, "Racing": 1}
    assert "Unused" in _names(api.get("/catalog/genres").json())
    found = api.get("/catalog/genres", {**asked, "q": "r", "limit": 2}).json()
    assert len(found) == 2
    platforms = _names(api.get("/catalog/platforms", asked).json())
    assert platforms == {switch.name: 3, nds.name: 1}

    # A sold copy is gone from there.
    stocked["sonic"].status = "sold"
    stocked["sonic"].save()
    assert "Sega" not in _names(api.get("/catalog/companies", asked).json())
    assert nds.name not in _names(api.get("/catalog/platforms", asked).json())


def test_pages_show_copies(
    api: Any,
    library: Library,
    stocked: dict[str, Item],
    switch: Platform,
    nds: Platform,
    make_release: Callable[..., Release],
) -> None:
    zelda = stocked["zelda"]
    other = make_release("Not Mine", switch, year=2020, publisher="Nintendo", genres=("RPG",))
    second = Item.objects.create(library=library, release=zelda.release, title_override="Signed")
    asked = {"library": library.pk}

    genre = Genre.objects.get(name="RPG")
    page = api.get(f"/catalog/genres/{genre.pk}", asked).json()
    assert {(w["title"], w["item_id"]) for w in page["works"]} == {
        ("Zelda: Breath of the Wild", str(zelda.pk)),
        ("Signed", str(second.pk)),
    }
    assert {w["id"] for w in page["works"]} == {str(zelda.release.work_id)}
    assert page["works"][0]["platforms"][0]["name"] == switch.name
    assert {r["name"]: r["count"] for r in page["related"]}["Adventure"] == 2
    whole = api.get(f"/catalog/genres/{genre.pk}").json()["works"]
    assert [(w["title"], w["item_id"]) for w in whole] == [
        ("Zelda: Breath of the Wild", None),
        ("Not Mine", None),
    ]

    company = Company.objects.get(name="Nintendo")
    assert len(api.get(f"/catalog/companies/{company.pk}", asked).json()["published"]) == 3
    games = api.get(f"/catalog/platforms/{switch.pk}/games", asked).json()
    assert len(games["works"]) == 3
    assert other.work.title not in {w["title"] for w in games["works"]}
    # What the library has nothing of is an empty page, not a missing one.
    empty = Genre.objects.create(name="Unused")
    assert api.get(f"/catalog/genres/{empty.pk}", asked).json()["works"] == []


def test_series_and_subsidiaries_the_library_has(
    api: Any, library: Library, stocked: dict[str, Item]
) -> None:
    franchise = Franchise.objects.create(name="Mario")
    kart = Series.objects.create(name="Mario Kart", franchise=franchise)
    Series.objects.create(name="Mario Party", franchise=franchise)
    stocked["mk8"].release.work.series.add(kart)
    stocked["mk8"].release.work.franchises.add(franchise)
    nintendo = Company.objects.get(name="Nintendo")
    Company.objects.filter(name="Nintendo EPD").update(parent=nintendo)
    Company.objects.create(name="Elsewhere", parent=nintendo)
    asked = {"library": library.pk}

    page = api.get(f"/catalog/franchises/{franchise.pk}", asked).json()
    assert [p["name"] for p in page["parts"]] == ["Mario Kart"]
    assert [w["title"] for w in page["works"]] == ["Mario Kart 8 Deluxe"]
    series = api.get(f"/catalog/series/{kart.pk}", asked).json()
    assert len(series["works"]) == 1
    company = api.get(f"/catalog/companies/{nintendo.pk}", asked).json()["company"]
    assert [s["name"] for s in company["subsidiaries"]] == ["Nintendo EPD"]


def test_a_library_one_may_not_see(other_api: Any, library: Library, switch: Platform) -> None:
    genre = Genre.objects.create(name="RPG")
    for path in (
        "companies",
        f"genres/{genre.pk}",
        "platforms",
        f"platforms/{switch.pk}/games",
    ):
        assert other_api.get(f"/catalog/{path}", {"library": library.pk}).status_code == 404


def test_catalog_games(api: Any, stocked: dict[str, Item]) -> None:
    games = {g["title"]: g for g in api.get("/catalog/games").json()}
    assert len(games) == 3
    zelda = games["Zelda: Breath of the Wild"]
    assert zelda["genres"] == ["Adventure", "RPG"]
    assert zelda["developers"] == ["Nintendo EPD"]
    assert zelda["item_id"] is None
