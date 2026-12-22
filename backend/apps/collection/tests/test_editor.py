"""The editor saves a game, its releases and copies in one request – or nothing."""

import io
from typing import Any

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from apps.accounts.models import User
from apps.catalog.models import Barcode, Release, ReviewStatus
from apps.collection.models import Item, Library, LibraryMember, Role


@pytest.fixture
def zelda(stocked: dict[str, Item]) -> Item:
    return stocked["zelda"]


def test_every_level_in_one_go(api: Any, zelda: Item) -> None:
    release = zelda.release
    Barcode.objects.create(code="0045496420055", release=release, source="manual")
    saved = api.patch(
        f"/editor/{release.work_id}",
        {
            "work": {
                "title": "Breath of the Wild",
                "game_modes": ["Single player", " Single player ", ""],
                "perspectives": ["Third person"],
                "languages": {"German": ["audio", "audio"], "Klingon": []},
                "genres": [{"name": "Adventure"}],
            },
            "releases": [
                {
                    "id": str(release.pk),
                    "edition": "Limited",
                    "players_offline": 1,
                    "barcodes": ["4006381333931"],
                }
            ],
            "items": [{"id": str(zelda.pk), "title_override": "My Zelda", "condition": "good"}],
        },
    )
    assert saved.status_code == 204, saved.content
    work = api.get(f"/catalog/works/{release.work_id}").json()
    assert (work["title"], work["game_modes"]) == ("Breath of the Wild", ["Single player"])
    assert (work["perspectives"], work["languages"]) == (["Third person"], {"German": ["audio"]})
    assert [genre["name"] for genre in work["genres"]] == ["Adventure"]
    [shown] = work["releases"]
    # A title of its own is none if it says the same as the game.
    assert (shown["title"], shown["edition"], shown["players_offline"]) == (
        "Breath of the Wild",
        "Limited",
        1,
    )
    # Exactly the barcodes sent: the old one is gone.
    assert shown["barcodes"] == ["4006381333931"]
    zelda.refresh_from_db()
    assert (zelda.title_override, zelda.condition) == ("My Zelda", "good")

    # Only what is sent changes.
    body = {"releases": [{"id": str(release.pk), "players_offline": None}]}
    assert api.patch(f"/editor/{release.work_id}", body).status_code == 204
    release.refresh_from_db()
    assert (release.players_offline, release.edition) == (None, "Limited")
    assert release.barcodes.count() == 1


def test_one_failure_saves_nothing(api: Any, stocked: dict[str, Item], zelda: Item) -> None:
    work, title = zelda.release.work, zelda.release.work.title
    taken = Barcode.objects.create(
        code="4006381333931", release=stocked["sonic"].release, source="manual"
    )
    url = f"/editor/{work.pk}"
    release = {"id": str(zelda.release_id), "barcodes": [taken.code]}
    failed = api.patch(url, {"work": {"title": "New"}, "releases": [release]})
    assert failed.status_code == 409
    work.refresh_from_db()
    assert work.title == title
    # Releases and copies of another game are none of this one's.
    foreign = {"id": str(stocked["sonic"].release_id), "edition": "x"}
    assert api.patch(url, {"releases": [foreign]}).status_code == 400
    assert api.patch(url, {"items": [{"id": str(stocked["sonic"].pk)}]}).status_code == 400
    wrong = {"work": {"languages": {"German": ["smell"]}}}
    assert api.patch(url, wrong).status_code == 422


def test_each_level_asks_for_its_own_rights(
    other_api: Any, other: User, library: Library, zelda: Item
) -> None:
    url = f"/editor/{zelda.release.work_id}"
    copy = {"items": [{"id": str(zelda.pk), "notes": "hi"}]}
    release = {"releases": [{"id": str(zelda.release_id), "edition": "x"}]}
    assert other_api.patch(url, copy).status_code == 404  # a library bob can't see
    member = LibraryMember.objects.create(library=library, user=other, role=Role.VIEWER)
    assert other_api.patch(url, copy).status_code == 403
    member.role = Role.EDITOR
    member.save()
    assert other_api.patch(url, copy).status_code == 204
    assert other_api.patch(url, {"work": {"title": "x"}}).status_code == 403
    assert other_api.patch(url, {**copy, **release}).status_code == 403
    # What bob entered himself he may correct until it is reviewed.
    Release.objects.filter(pk=zelda.release_id).update(
        created_by=other, review_status=ReviewStatus.PENDING
    )
    assert other_api.patch(url, release).status_code == 204


def test_a_release_without_cover_shows_the_games(
    api: Any, other_api: Any, zelda: Item, settings: Any, tmp_path: Any
) -> None:
    settings.MEDIA_ROOT = tmp_path
    content = io.BytesIO()
    Image.new("RGB", (5, 7), "red").save(content, "PNG")
    url = f"/catalog/releases/{zelda.release_id}/cover"
    uploaded = api.client.post(
        f"/api{url}", {"file": SimpleUploadedFile("c.png", content.getvalue())}
    )
    assert uploaded.json()["cover_source"] == "upload"
    assert other_api.delete(url).status_code == 403
    removed = api.delete(url).json()
    assert (removed["cover_url"], removed["cover_source"]) == (None, "")
