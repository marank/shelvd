"""Remakes and what they are based on, collections and what is in them."""

import io
from typing import Any
from uuid import uuid4

import pytest
from django.core.files.base import ContentFile
from PIL import Image

from apps.catalog.models import Work, WorkPart
from apps.catalog.services import relations
from apps.catalog.services.merge import merge_works, move_release


@pytest.fixture
def games(make_release: Any, switch: Any) -> list[Work]:
    return [make_release(f"Quest {n}", switch, year=2000 + n).work for n in (1, 2, 3)]


def ids(works: list[dict[str, Any]]) -> list[str]:
    return [work["id"] for work in works]


def test_a_remake_and_its_original(api: Any, other_api: Any, games: list[Work]) -> None:
    first, remake, third = games
    path = f"/catalog/works/{remake.pk}"
    body = {"variant": "remake", "based_on_id": str(first.pk)}
    assert other_api.patch(path, body).status_code == 403
    found = api.patch(path, body).json()
    assert (found["variant"], found["based_on"]["title"]) == ("remake", "Quest 1")
    assert ids(api.get(f"/catalog/works/{first.pk}").json()["versions"]) == [str(remake.pk)]
    # Never itself, not in a circle either, and only a game there is.
    for base in (first.pk, remake.pk):
        refused = api.patch(f"/catalog/works/{first.pk}", {"based_on_id": str(base)})
        assert refused.status_code == 400
    assert api.patch(path, {"based_on_id": str(uuid4())}).status_code == 400
    cleared = api.patch(path, {"variant": None, "based_on_id": None}).json()
    assert (cleared["variant"], cleared["based_on"]) == (None, None)
    assert third.based_on is None


def test_a_collection_and_its_parts(api: Any, games: list[Work]) -> None:
    box, one, two = games
    path = f"/catalog/works/{box.pk}"
    found = api.patch(
        path, {"variant": "collection", "part_ids": [str(two.pk), str(one.pk)]}
    ).json()
    assert ids(found["parts"]) == [str(two.pk), str(one.pk)]
    assert ids(api.get(f"/catalog/works/{one.pk}").json()["part_of"]) == [str(box.pk)]
    assert api.patch(f"/catalog/works/{one.pk}", {"part_ids": [str(box.pk)]}).status_code == 400
    assert api.patch(path, {"part_ids": [str(box.pk)]}).status_code == 400
    assert ids(api.patch(path, {"part_ids": [str(one.pk)]}).json()["parts"]) == [str(one.pk)]


def test_relations_follow_a_merged_game(games: list[Work], make_release: Any, switch: Any) -> None:
    first, double, box = games
    remake = make_release("Quest 1 Remake", switch).work
    relations.set_based_on(remake, double.pk)
    remake.variant = "remake"
    remake.save()
    relations.set_parts(box, [double.pk])
    merge_works(double, first)
    remake.refresh_from_db()
    assert remake.based_on == first
    assert [link.part for link in box.part_links.all()] == [first]
    # Merging a remake into its original leaves the original on its own.
    merge_works(remake, first)
    first.refresh_from_db()
    assert first.based_on is None
    # A box merged into what it contains doesn't contain itself.
    merge_works(box, first)
    assert not WorkPart.objects.exists()


def test_a_source_only_adds(games: list[Work]) -> None:
    first, remake, box = games
    relations.from_source(remake, "remake", first, [box])
    remake.refresh_from_db()
    assert (remake.variant, remake.based_on) == ("remake", first)
    assert [link.part for link in box.part_links.all()] == [remake]
    # The other way round would be a circle: only what it is, not of what.
    relations.from_source(first, "remaster", remake, [])
    assert (first.variant, first.based_on) == ("remaster", None)
    # What somebody said themselves stays.
    Work.objects.filter(pk=box.pk).update(relations_by_hand=True)
    box.refresh_from_db()
    relations.from_source(box, "remaster", None, [])
    relations.from_source(first, "", None, [box])
    assert box.variant == ""
    assert box.part_links.count() == 1


def test_the_chosen_cover_and_sort_title(
    api: Any, make_release: Any, switch: Any, nds: Any
) -> None:
    early = make_release("Example VII", switch, year=2001)
    late = make_release("Other", nds).work.releases.get()
    move_release(late, early.work)
    picture = io.BytesIO()
    Image.new("RGB", (30, 40)).save(picture, "JPEG")
    for release in (early, late):
        release.refresh_from_db()
        release.cover.save("cover.jpg", ContentFile(picture.getvalue()))
    path = f"/catalog/works/{early.work_id}"
    first = api.get(path).json()["cover_url"]
    chosen = next(release for release in (early, late) if release.cover.url != first)
    body = {"cover_release_id": str(chosen.pk), "sort_title": " Example 07 "}
    found = api.patch(path, body).json()
    assert found["cover_url"] == chosen.cover.url
    assert (found["cover_release_id"], found["sort_title"]) == (str(chosen.pk), "Example 07")
    other = make_release("Third", switch)
    assert api.patch(path, {"cover_release_id": str(other.pk)}).status_code == 400
    # A release that leaves the game doesn't stand for it any more.
    chosen.refresh_from_db()
    move_release(chosen, None, "On its own")
    assert api.get(path).json()["cover_url"] == first
