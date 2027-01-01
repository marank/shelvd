"""One entry per game: which wishes are shown together, and what splits them."""

import datetime
from collections.abc import Callable
from typing import Any

import pytest

from apps.catalog.models import Platform, Release
from apps.collection.models import Item, Library, LibraryMember
from apps.tracking.models import WishlistEntry

Wish = Callable[..., dict[str, Any]]


@pytest.fixture
def game(make_release: Callable[..., Release], switch: Platform, nds: Platform) -> list[Release]:
    """One game for two platforms, both to come in the same quarter."""
    first = make_release("Celeste", switch)
    second = Release.objects.create(work=first.work, platform=nds, region="pal")
    for release in (first, second):
        come_out(release, datetime.date(2099, 4, 1), "quarter")
    return [first, second]


def come_out(release: Release, day: datetime.date | None, precision: str = "day") -> None:
    release.release_date, release.release_precision = day, precision
    release.save()


@pytest.fixture
def wish(api: Any) -> Wish:
    def make(release: Release, **values: Any) -> dict[str, Any]:
        made = api.post("/watchlist", {"release_id": str(release.pk), **values})
        assert made.status_code == 201, made.json()
        return dict(made.json())

    return make


def platforms(api: Any) -> list[list[str]]:
    """The platforms of every entry on the list."""
    return [[r["platform"]["name"] for r in e["releases"]] for e in api.get("/watchlist").json()]


def test_a_second_platform_joins_the_entry(
    api: Any, library: Library, game: list[Release], wish: Wish
) -> None:
    first = wish(game[0], notes="for the trip", price="20")
    joined = wish(game[1], notes="or this", library_id=str(library.pk))
    assert joined["id"] == first["id"]
    assert [r["id"] for r in joined["releases"]] == [str(r.pk) for r in game]
    assert (joined["price"], joined["notes"]) == ("20.00", "for the trip\nor this")
    assert joined["library"]["name"] == library.name
    # Found by any of its platforms; what is changed holds for all.
    second = WishlistEntry.objects.get(release=game[1])
    assert api.get(f"/watchlist/{second.pk}").json()["id"] == first["id"]
    api.patch(f"/watchlist/{first['id']}", {"shop": "Corner Shop"})
    assert set(WishlistEntry.objects.values_list("shop", flat=True)) == {"Corner Shop"}
    assert api.delete(f"/watchlist/{first['id']}").status_code == 204
    assert not WishlistEntry.objects.exists()


def test_only_what_comes_out_at_the_same_time_is_together(
    api: Any, game: list[Release], wish: Wish, switch: Platform, nds: Platform
) -> None:
    for release in game:
        wish(release)
    both, apart = [[switch.name, nds.name]], [[switch.name], [nds.name]]
    assert platforms(api) == both
    come_out(game[1], datetime.date(2099, 7, 1), "quarter")
    assert platforms(api) == apart
    # Both out, on whichever day – or nobody knows when: together again.
    come_out(game[0], datetime.date(2017, 1, 5))
    come_out(game[1], datetime.date(2018, 1, 5))
    assert platforms(api) == both
    come_out(game[1], None)
    assert platforms(api) == both
    come_out(game[1], None, "tba")
    assert platforms(api) == apart


def test_bought_is_one_platform(api: Any, game: list[Release], wish: Wish, nds: Platform) -> None:
    path = f"/watchlist/{wish(game[0])['id']}"
    wish(game[1])
    assert api.patch(path, {"status": "bought"}).status_code == 400
    assert api.patch(path, {"status": "bought", "release_id": str(nds.pk)}).status_code == 400
    bought = api.patch(path, {"status": "bought", "release_id": str(game[1].pk), "price": "9"})
    assert [r["id"] for r in bought.json()["releases"]] == [str(game[1].pk)]
    assert len(platforms(api)) == 2
    assert WishlistEntry.objects.get(release=game[0]).price is None
    # Taken back it is one entry again.
    undone = {"status": "watching", "price": None}
    back = api.patch(f"/watchlist/{bought.json()['id']}", undone).json()
    assert len(back["releases"]) == 2
    # Ordered at once it never joins.
    api.delete(path)
    wish(game[0])
    wish(game[1], status="preordered")
    assert len(platforms(api)) == 2


def test_the_platforms_can_be_picked(api: Any, game: list[Release], wish: Wish) -> None:
    path = f"/watchlist/{wish(game[0], notes='gift')['id']}"
    ids = [str(r.pk) for r in game]
    assert len(api.patch(path, {"release_ids": ids}).json()["releases"]) == 2
    assert set(WishlistEntry.objects.values_list("notes", flat=True)) == {"gift"}
    # The one the entry was opened with may be the one to go.
    left = api.patch(path, {"release_ids": ids[1:]}).json()
    assert [r["id"] for r in left["releases"]] == ids[1:]
    foreign = {"release_ids": ["00000000-0000-0000-0000-000000000000"]}
    ordered = {"release_ids": ids, "status": "bought"}
    wrongs: list[dict[str, Any]] = [{"release_ids": []}, foreign, ordered]
    for wrong in wrongs:
        assert api.patch(f"/watchlist/{left['id']}", wrong).status_code == 400
    assert WishlistEntry.objects.count() == 1


def test_one_platform_arrives(api: Any, library: Library, game: list[Release], wish: Wish) -> None:
    path = f"/watchlist/{wish(game[0])['id']}/take-over"
    wish(game[1])
    target = {"library_id": str(library.pk)}
    assert api.post(path, target).status_code == 400
    assert api.post(path, {**target, "release_id": str(game[0].pk)}).status_code == 201
    assert Item.objects.get().release == game[0]
    assert WishlistEntry.objects.get().release == game[1]


def test_what_others_see(
    api: Any, other_api: Any, other: Any, library: Library, game: list[Release], wish: Wish
) -> None:
    LibraryMember.objects.create(library=library, user=other, role="viewer")
    for release in game:
        wish(release, library_id=str(library.pk), shop="Corner Shop", price="20", notes="gift")
    [seen] = other_api.get("/watchlist").json()
    assert len(seen["releases"]) == 2
    assert (seen["shop"], seen["price"], seen["notes"], seen["is_mine"]) == ("", None, "", False)
