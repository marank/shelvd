from datetime import date
from decimal import Decimal
from typing import Any

from apps.collection.models import Item, Library, Location


def titles(api: Any, library: Library, sort: str, **params: Any) -> list[str]:
    response = api.get(f"/libraries/{library.pk}/items", {"sort": sort, **params})
    assert response.status_code == 200, response.json()
    return [item["title"] for item in response.json()["items"]]


def test_levels_directions_and_empty_last(
    api: Any, library: Library, stocked: dict[str, Item]
) -> None:
    box = Location.objects.create(library=library, name="Box A", kind="box")
    stocked["mk8"].location = box
    stocked["mk8"].current_value = Decimal(50)
    stocked["mk8"].save()
    stocked["sonic"].current_value = Decimal(20)
    stocked["sonic"].save()
    # Year descending, then title: 2017 (Mario, Zelda) before 2005.
    assert titles(api, library, "-release.year,game.title") == [
        "Mario Kart 8 Deluxe",
        "Zelda: Breath of the Wild",
        "Sonic Rush",
    ]
    # Zelda has no value: last in both directions.
    assert titles(api, library, "copy.value")[-1] == "Zelda: Breath of the Wild"
    assert titles(api, library, "-copy.value") == [
        "Mario Kart 8 Deluxe",
        "Sonic Rush",
        "Zelda: Breath of the Wild",
    ]
    # Copies without a box after the one in a box; ties by title.
    assert titles(api, library, "location.box") == [
        "Mario Kart 8 Deluxe",
        "Sonic Rush",
        "Zelda: Breath of the Wild",
    ]
    assert api.get(f"/libraries/{library.pk}/items", {"sort": "colour"}).status_code == 400


def test_views_store_sort_levels(api: Any, library: Library) -> None:
    path = f"/libraries/{library.pk}/overviews"
    created = api.post(path, {"name": "Boxes", "sort": "location.box,-release.number"})
    assert created.json()["sort"] == "location.box,-release.number"
    assert api.post(path, {"name": "x", "sort": "box,colour"}).status_code == 400


def test_public_sort_ignores_private_fields(
    anon_api: Any, library: Library, stocked: dict[str, Item]
) -> None:
    library.public_token = "tok"
    library.save()
    stocked["zelda"].current_value = Decimal(99)
    stocked["zelda"].save()
    response = anon_api.get("/public/libraries/tok/items", {"sort": "-copy.value"})
    # The value isn't public: sorted by title only.
    assert next(i["title"] for i in response.json()["items"]) == "Mario Kart 8 Deluxe"


def test_a_coarse_first_release_counts_from_its_end(
    api: Any, library: Library, stocked: dict[str, Item]
) -> None:
    dates = {"mk8": ("2027-01-01", "year"), "zelda": ("2027-03-05", "day"), "sonic": (None, "tba")}
    for name, (start, precision) in dates.items():
        work = stocked[name].release.work
        work.first_release_date = date.fromisoformat(start) if start else None
        work.first_release_precision = precision
        work.save()
    kart, zelda, sonic = "Mario Kart 8 Deluxe", "Zelda: Breath of the Wild", "Sonic Rush"
    assert titles(api, library, "game.first_release") == [zelda, kart, sonic]
    assert titles(api, library, "-game.first_release") == [kart, zelda, sonic]
    assert titles(api, library, "game.title", where="game.first_release<=2027-06-30") == [zelda]
    assert titles(api, library, "game.title", where="game.first_release!?") == [sonic]
