from collections.abc import Callable
from typing import Any

from apps.catalog.models import Franchise, Platform, Release
from apps.collection.models import Item, Library


def test_the_title_comes_before_anything_else(
    api: Any, library: Library, switch: Platform, make_release: Callable[..., Release]
) -> None:
    franchise = Franchise.objects.create(name="Mario")
    for title in ("Bowser", "Supermario", "Super Mario Odyssey", "Mario Tennis", "Mário"):
        release = make_release(title, switch)
        release.work.franchises.add(franchise)
        Item.objects.create(library=library, release=release)

    def found(q: str, **params: Any) -> list[str]:
        response = api.get(
            f"/libraries/{library.pk}/items", {"q": q, "sort": "relevance", **params}
        )
        assert response.status_code == 200
        return [item["title"] for item in response.json()["items"]]

    # The very title, one starting with it, a word of it, within a word, only the franchise.
    ranked = ["Mário", "Mario Tennis", "Super Mario Odyssey", "Supermario", "Bowser"]
    assert found("mario") == ranked
    assert found("mario", limit=2, offset=2) == ranked[2:4]
    # Every word counts, also one that is the platform's.
    assert found("mario switch tennis")[0] == "Mario Tennis"
