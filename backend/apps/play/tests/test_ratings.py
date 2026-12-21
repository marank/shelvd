from collections.abc import Callable
from typing import Any

import pytest
from django.db import IntegrityError, transaction

from apps.accounts.models import User
from apps.catalog.models import Platform, Release, Work
from apps.catalog.services.merge import merge_works
from apps.collection.models import Item, Library, LibraryMember
from apps.play.models import PlayRating


def test_a_rating_per_person_and_game(
    api: Any, other_api: Any, make_release: Callable[..., Release], switch: Platform
) -> None:
    work = make_release("Hades", switch).work
    path = f"/play/ratings/{work.pk}"
    assert api.get(path).json() == {"work_id": str(work.pk), "rating": None}
    assert api.put(path, {"rating": 9}).json() == {"work_id": str(work.pk), "rating": 9}
    assert api.put(path, {"rating": 8}).json()["rating"] == 8
    assert PlayRating.objects.count() == 1
    # Each their own.
    assert other_api.get(path).json()["rating"] is None
    other_api.put(path, {"rating": 3})
    assert api.get(path).json()["rating"] == 8

    for wrong in (0, 11, 7.5):
        assert api.put(path, {"rating": wrong}).status_code == 422
    unknown = "/play/ratings/00000000-0000-0000-0000-000000000000"
    assert api.put(unknown, {"rating": 5}).status_code == 404
    assert api.delete(path).status_code == 204
    assert api.get(path).json()["rating"] is None
    assert other_api.get(path).json()["rating"] == 3
    # The states' paths still answer beside it.
    assert api.get("/play", {"work": str(work.pk)}).json() == []


def test_the_rating_is_the_games_on_every_copy(
    api: Any,
    other_api: Any,
    other: User,
    library: Library,
    make_release: Callable[..., Release],
    switch: Platform,
    nds: Platform,
) -> None:
    hades = make_release("Hades", switch)
    goty = Release.objects.create(
        work=hades.work, platform=nds, region="pal", title="Hades", edition="Game of the Year"
    )
    celeste, tetris = make_release("Celeste", switch), make_release("Tetris", switch)
    for release in (hades, goty, celeste, tetris):
        Item.objects.create(library=library, release=release)
    LibraryMember.objects.create(library=library, user=other, role="viewer")
    api.put(f"/play/ratings/{hades.work_id}", {"rating": 9})
    api.put(f"/play/ratings/{celeste.work_id}", {"rating": 10})
    other_api.put(f"/play/ratings/{tetris.work_id}", {"rating": 2})
    items = f"/libraries/{library.pk}/items"

    def titles(client: Any, **query: str) -> list[str]:
        return [i["title"] for i in client.get(items, query).json()["items"]]

    # Every edition and platform of the game carries it.
    rated = {
        (i["title"], i["release"]["edition"]): i["played"]["rating"]
        for i in api.get(items).json()["items"]
    }
    assert rated == {
        ("Hades", ""): 9,
        ("Hades", "Game of the Year"): 9,
        ("Celeste", ""): 10,
        ("Tetris", ""): None,
    }
    assert titles(api, where="play.rating>=9", sort="game.title") == ["Celeste", "Hades", "Hades"]
    assert titles(api, where="play.rating!?") == ["Tetris"]
    assert titles(api, sort="-play.rating")[0] == "Celeste"
    assert titles(api, sort="play.rating")[-1] == "Tetris"  # not rated: last either way
    nodes = api.get(f"/libraries/{library.pk}/tree", {"group_by": "play.rating"}).json()["nodes"]
    assert [(n["label"], n["count"]) for n in nodes] == [("10", 1), ("9", 2), ("", 1)]
    # Another member sees their own.
    assert titles(other_api, where="play.rating>=1") == ["Tetris"]


def test_ratings_follow_a_merged_game(user: User, other: User) -> None:
    source, target = Work.objects.create(title="Old"), Work.objects.create(title="New")
    PlayRating.objects.create(user=user, work=source, rating=4)
    PlayRating.objects.create(user=user, work=target, rating=7)
    PlayRating.objects.create(user=other, work=source, rating=6)
    merge_works(source, target)
    assert {r.user.get_username(): r.rating for r in PlayRating.objects.filter(work=target)} == {
        "alice": 7,
        "bob": 6,
    }
    assert str(PlayRating.objects.filter(work=target).first()).endswith(")")
    with pytest.raises(IntegrityError), transaction.atomic():
        PlayRating.objects.create(user=user, work=Work.objects.create(title="X"), rating=11)
