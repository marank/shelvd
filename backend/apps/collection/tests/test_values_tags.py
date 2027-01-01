from decimal import Decimal
from typing import Any

from django.utils.timezone import localdate

from apps.catalog.models import Series
from apps.collection.models import Item, Library, LibraryMember


def test_tags_values_and_new_groupings(
    api: Any, library: Library, stocked: dict[str, Item]
) -> None:
    path = f"/libraries/{library.pk}/items"
    zelda = stocked["zelda"]
    patched = api.patch(
        f"{path}/{zelda.pk}", {"current_value": "120.50", "tags": ["Steelbook", " signed ", ""]}
    ).json()
    assert patched["tags"] == ["Steelbook", "signed"]
    assert patched["current_value"] == "120.50"
    api.patch(f"{path}/{stocked['mk8'].pk}", {"current_value": "30"})
    created = api.post(
        path, {"release_id": str(stocked["sonic"].release_id), "tags": ["Steelbook"]}
    ).json()
    assert created["tags"] == ["Steelbook"]
    assert api.patch(f"{path}/{zelda.pk}", {"notes": "x"}).json()["tags"] == ["Steelbook", "signed"]

    release = zelda.release
    release.age_rating = "USK 12"
    release.save()
    release.work.series.set([Series.objects.create(name="The Legend of Zelda")])

    tree = api.get(f"/libraries/{library.pk}/tree", {"group_by": "platform.name"}).json()
    assert Decimal(tree["total_value"]) == Decimal("150.50")
    switch = next(n for n in tree["nodes"] if n["label"] == "Nintendo Switch")
    assert Decimal(switch["value"]) == Decimal("150.50")
    tags = api.get(f"/libraries/{library.pk}/tree", {"group_by": "copy.tags"}).json()["nodes"]
    assert [(n["label"], n["count"]) for n in tags] == [("signed", 1), ("Steelbook", 2), ("", 2)]
    series = api.get(
        f"/libraries/{library.pk}/tree", {"group_by": ["game.series", "release.age_rating"]}
    ).json()
    zelda_node = next(n for n in series["nodes"] if n["label"] == "The Legend of Zelda")
    assert zelda_node["children"][0]["label"] == "USK 12"
    media = api.get(f"/libraries/{library.pk}/tree", {"group_by": "game.kind"}).json()["nodes"]
    assert [n["key"] for n in media] == ["game"]

    assert api.get(path, {"q": "steelbook"}).json()["count"] == 2
    by_value = api.get(path, {"sort": "-copy.value"}).json()["items"]
    assert by_value[0]["id"] == str(zelda.pk)
    assert api.get(path, {"q": "zelda usk"}).json()["count"] == 1

    library.public_token = "tok"
    library.save()
    public = api.get(
        "/public/libraries/tok/tree", {"group_by": ["platform.name", "game.series"]}
    ).json()
    assert public["total_value"] == "0"
    assert all(n["value"] == "0" for n in public["nodes"])
    assert all(c["value"] == "0" for n in public["nodes"] for c in n["children"])


def test_title_sort_ignores_articles(
    api: Any, library: Library, make_release: Any, switch: Any
) -> None:
    for title in ("The Witcher 3", "Astral Chain", "Die Siedler", "Zelda"):
        Item.objects.create(library=library, release=make_release(title, switch))
    items = api.get(f"/libraries/{library.pk}/items").json()["items"]
    assert [i["title"] for i in items] == ["Astral Chain", "Die Siedler", "The Witcher 3", "Zelda"]
    letters = api.get(f"/libraries/{library.pk}/tree", {"group_by": "game.letter"}).json()["nodes"]
    assert [n["label"] for n in letters] == ["A", "S", "W", "Z"]


def test_an_accent_makes_no_letter_of_its_own(
    api: Any, library: Library, make_release: Any, switch: Any
) -> None:
    for title in ("Ōkami", "Octopath Traveler", "1080° Snowboarding"):
        Item.objects.create(library=library, release=make_release(title, switch))
    body = api.get(f"/libraries/{library.pk}/items", {"section": "game.letter"}).json()
    assert [(s["label"], s["count"]) for s in body["sections"]] == [("#", 1), ("O", 2)]
    assert [i["title"] for i in body["items"]][1:] == ["Octopath Traveler", "Ōkami"]


def test_release_and_work_fields(api: Any, make_release: Any, switch: Any) -> None:
    release = make_release("Hades", switch)
    body = api.patch(
        f"/catalog/releases/{release.pk}",
        {"age_rating": "PEGI 12", "product_code": "LA-H-AXVXA-EUR", "release_number": 7},
    ).json()
    assert (body["age_rating"], body["product_code"], body["release_number"]) == (
        "PEGI 12",
        "LA-H-AXVXA-EUR",
        7,
    )
    assert (
        api.patch(f"/catalog/releases/{release.pk}", {"release_number": None}).json()[
            "release_number"
        ]
        is None
    )
    # A typed name is cleaned; picking the same name again (any case) finds it.
    work = api.patch(f"/catalog/works/{release.work_id}", {"series": [{"name": " Hades "}]}).json()
    assert [s["name"] for s in work["series"]] == ["Hades"]
    again = api.patch(f"/catalog/works/{release.work_id}", {"series": [{"name": "hades"}]})
    assert again.json()["series"] == work["series"]
    assert Series.objects.filter(name__iexact="hades").count() == 1
    created = api.post(
        "/catalog/releases",
        {
            "title": "Celeste",
            "platform_id": str(switch.pk),
            "series": [{"name": "Celeste"}],
            "age_rating": "USK 6",
        },
    ).json()
    assert ([s["name"] for s in created["series"]], created["age_rating"]) == (["Celeste"], "USK 6")


def test_when_a_value_was_so_and_what_became_of_a_sold_copy(
    api: Any, other_api: Any, other: Any, library: Library, stocked: dict[str, Item]
) -> None:
    path = f"/libraries/{library.pk}/items"
    copy = f"{path}/{stocked['zelda'].pk}"
    today = localdate().isoformat()
    assert api.patch(copy, {"current_value": "20"}).json()["valued_on"] == today
    dated = {"current_value": "25", "valued_on": "2026-01-02"}
    assert api.patch(copy, dated).json()["valued_on"] == "2026-01-02"
    # The same value again isn't a new one.
    assert api.patch(copy, {"current_value": "25"}).json()["valued_on"] == "2026-01-02"
    sold = {"status": "sold", "sold_on": "2026-05-01", "sold_price": "30"}
    assert api.patch(copy, sold).json()["sold_price"] == "30.00"
    assert api.get(path, {"where": "copy.sold_price>=30", "status": "sold"}).json()["count"] == 1

    LibraryMember.objects.create(library=library, user=other, role="viewer")
    seen = other_api.get(f"/items/{stocked['zelda'].pk}").json()
    assert (seen["sold_price"], seen["valued_on"]) == (None, None)
    assert api.patch(copy, {"current_value": None}).json()["valued_on"] is None


def test_a_title_of_its_own_to_sort_by(
    api: Any, library: Library, stocked: dict[str, Item]
) -> None:
    work = stocked["zelda"].release.work
    work.sort_title = "Aaa"
    work.save()
    path = f"/libraries/{library.pk}/items"
    assert api.get(path, {"sort": "game.title"}).json()["items"][0]["title"] == work.title
    # A copy that is called otherwise goes by its own title.
    stocked["zelda"].title = "Zzz"
    stocked["zelda"].save()
    assert api.get(path, {"sort": "-game.title"}).json()["items"][0]["title"] == "Zzz"
