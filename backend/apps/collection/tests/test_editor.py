"""The editor saves a game, its releases and copies in one request – or nothing."""

import io
import json
from typing import Any

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils.translation import override
from PIL import Image

from apps.accounts.models import User
from apps.catalog.models import Barcode, Release, ReviewStatus
from apps.collection.models import Item, Library, LibraryMember, Role
from apps.collection.schemas import PublicItemOut
from apps.providers.services import covers
from apps.providers.services.integrations import encrypt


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
                "first_release_date": "2027-05-01",
                "first_release_precision": "year",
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
    assert saved.status_code == 200, saved.content
    work = api.get(f"/catalog/works/{release.work_id}").json()
    assert (work["title"], work["game_modes"]) == ("Breath of the Wild", ["Single player"])
    assert (work["first_release_date"], work["first_release_precision"]) == ("2027-01-01", "year")
    assert work["releases"][0]["first_release_precision"] == "year"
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
    assert api.patch(f"/editor/{release.work_id}", body).status_code == 200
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
    assert other_api.patch(url, copy).status_code == 200
    assert other_api.patch(url, {"work": {"title": "x"}}).status_code == 403
    assert other_api.patch(url, {**copy, **release}).status_code == 403
    # What bob entered himself he may correct until it is reviewed.
    Release.objects.filter(pk=zelda.release_id).update(
        created_by=other, review_status=ReviewStatus.PENDING
    )
    assert other_api.patch(url, release).status_code == 200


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


def test_a_new_release_is_saved_with_the_rest(
    api: Any, other_api: Any, stocked: dict[str, Item], zelda: Item
) -> None:
    url, platform = f"/editor/{zelda.release.work_id}", str(stocked["sonic"].release.platform_id)
    new = {"platform_id": platform, "edition": "Steelbook", "barcodes": ["4006381333931"]}
    saved = api.patch(url, {"work": {"title": "Renamed"}, "new_releases": [new]})
    assert saved.status_code == 200, saved.content
    [added] = saved.json()["added"]
    release = Release.objects.get(pk=added)
    assert (release.work_id, str(release.platform_id)) == (zelda.release.work_id, platform)
    assert (release.display_title, release.edition) == ("Renamed", "Steelbook")
    assert release.review_status == ReviewStatus.APPROVED
    assert [b.code for b in release.barcodes.all()] == ["4006381333931"]

    # Not without a platform, and only by those who edit a library.
    assert api.patch(url, {"new_releases": [{"edition": "x"}]}).status_code == 422
    assert other_api.patch(url, {"new_releases": [{"platform_id": platform}]}).status_code == 403


def test_descriptions_come_down_language_by_language(api: Any, zelda: Item) -> None:
    url, release = f"/editor/{zelda.release.work_id}", str(zelda.release_id)
    copy = f"/items/{zelda.pk}"
    body = {
        "work": {"summaries": {"de": "Spiel", "en": "Game"}, "remarks": {"en": "On the game"}},
        "releases": [{"id": release, "summaries": {"en": "Box"}, "remarks": {"en": "On the box"}}],
        "items": [{"id": str(zelda.pk), "summaries": {"fr": "Copie"}, "remarks": {"en": "Mine"}}],
    }
    assert api.patch(url, body).status_code == 200

    def read(language: str) -> Any:
        return api.client.get(f"/api{copy}", headers={"accept-language": language})

    shown = read("en").json()
    assert (shown["release"]["summary"], shown["release"]["summary_language"]) == ("Box", "en")
    assert read("de").json()["release"]["summary"] == "Spiel"
    # Each level keeps what is its own; what is said beside it isn't handed on.
    assert (shown["summaries"], shown["release"]["summaries"]) == ({"fr": "Copie"}, {"en": "Box"})
    assert shown["remarks"] == {"en": "Mine"}
    assert shown["release"]["remarks"] == {"en": "On the box"}
    work = api.get(f"/catalog/works/{zelda.release.work_id}").json()
    assert work["remarks"] == {"en": "On the game"}

    # Emptied, the level above shows again. Public pages never get the copy's words.
    mine = {"id": str(zelda.pk), "summaries": {"en": "My words", "fr": ""}}
    assert api.patch(url, {"items": [mine]}).status_code == 200
    assert read("en").json()["release"]["summary"] == "My words"
    zelda = Item.objects.get(pk=zelda.pk)
    with override("en"):
        public = PublicItemOut.from_orm(zelda).model_dump()
    assert public["release"]["summary"] == "Box"
    assert not {"remarks", "summaries"} & set(public)


def test_own_play_status_and_rating_go_along(api: Any, zelda: Item) -> None:
    release = zelda.release
    path = f"/editor/{release.work_id}"
    state = {
        "platform_id": str(release.platform_id),
        "status": "finished",
        "completed": True,
        "finished_on": "2026-05-04",
    }
    own = {"rating": {"rating": 9}, "states": [state]}
    copy = {"id": str(zelda.pk), "notes": "Done"}
    assert api.patch(path, {"items": [copy], "own": own}).status_code == 200
    played = api.get(f"/items/{zelda.pk}").json()["played"]
    assert (played["status"], played["completed"], played["rating"]) == ("finished", True, 9)

    # Left out, the rating stays; null takes it back.
    states = {"states": [{**state, "status": "dropped"}]}
    assert api.patch(path, {"own": states}).status_code == 200
    played = api.get(f"/items/{zelda.pk}").json()["played"]
    assert (played["status"], played["finished_on"], played["rating"]) == ("dropped", None, 9)
    assert api.patch(path, {"own": {"rating": None}}).status_code == 200
    assert api.get(f"/items/{zelda.pk}").json()["played"]["rating"] is None

    # With the rest or not at all.
    body = {"own": {"rating": {"rating": 3}, "states": [{**state, "platform_id": str(zelda.pk)}]}}
    assert api.patch(path, body).status_code == 404
    assert api.get(f"/items/{zelda.pk}").json()["played"]["rating"] is None


def test_a_new_copy_is_saved_with_the_rest(
    api: Any, stocked: dict[str, Item], zelda: Item, other_api: Any
) -> None:
    path = f"/editor/{zelda.release.work_id}"
    new = {
        "library_id": str(zelda.library_id),
        "release_id": str(zelda.release_id),
        "condition": "good",
        "tags": ["Signed"],
        "remarks": {"en": "The second one"},
    }
    saved = api.patch(path, {"new_items": [new]})
    assert saved.status_code == 200, saved.content
    [added] = saved.json()["added_items"]
    copy = Item.objects.get(pk=added)
    assert (copy.release_id, copy.condition, copy.format) == (zelda.release_id, "good", "physical")
    assert [tag.name for tag in copy.tags.all()] == ["Signed"]
    assert copy.remarks == {"en": "The second one"}

    # Only of this game's releases, and only in a library one may edit.
    foreign = {**new, "release_id": str(stocked["sonic"].release_id)}
    assert api.patch(path, {"new_items": [foreign]}).status_code == 400
    assert other_api.patch(path, {"new_items": [new]}).status_code == 404


def test_a_copy_moves_to_the_release_that_is_added(
    other: User, other_api: Any, zelda: Item, stocked: dict[str, Item]
) -> None:
    """Whoever edits the library may do that; the release waits for its review."""
    LibraryMember.objects.create(library=zelda.library, user=other, role=Role.EDITOR)
    path = f"/editor/{zelda.release.work_id}"
    new = {
        "platform_id": str(zelda.release.platform_id),
        "region": "jp",
        "item_ids": [str(zelda.pk)],
    }
    saved = other_api.patch(path, {"new_releases": [new]})
    assert saved.status_code == 200, saved.content
    zelda.refresh_from_db()
    assert str(zelda.release_id) == saved.json()["added"][0]
    assert zelda.release.review_status == ReviewStatus.PENDING

    # Another game's copy can't come along; then no release is added either.
    count = Release.objects.count()
    foreign = {**new, "item_ids": [str(stocked["sonic"].pk)]}
    assert other_api.patch(path, {"new_releases": [foreign]}).status_code == 400
    assert Release.objects.count() == count


def _picture(colour: str = "red") -> bytes:
    content = io.BytesIO()
    Image.new("RGB", (5, 7), colour).save(content, "PNG")
    return content.getvalue()


def _send(api: Any, url: str, data: dict[str, Any], **files: bytes) -> Any:
    sent = [SimpleUploadedFile(name, content) for name, content in files.items()]
    return api.client.post(f"/api{url}", {"payload": json.dumps(data), "files": sent})


def test_covers_are_saved_with_the_rest(
    api: Any, zelda: Item, settings: Any, tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings.MEDIA_ROOT = tmp_path
    release, work = zelda.release, zelda.release.work
    url = f"/editor/{work.pk}"
    token = encrypt(json.dumps({"source": "thegamesdb", "url": "https://x.example/c.png"}))
    monkeypatch.setattr(covers, "fetch", lambda token: (_picture("blue"), "image/png"))
    saved = _send(
        api,
        url,
        {
            "work": {"title": "Renamed", "cover": {"upload": "game"}},
            "releases": [{"id": str(release.pk), "cover": {"token": token}}],
            "new_releases": [
                {"platform_id": str(release.platform_id), "cover": {"upload": "added"}}
            ],
            "items": [{"id": str(zelda.pk), "cover": {"upload": "copy"}}],
        },
        game=_picture(),
        added=_picture(),
        copy=_picture(),
    )
    assert saved.status_code == 200, saved.content
    for entry in (work, release, zelda):
        entry.refresh_from_db()
    added = Release.objects.get(pk=saved.json()["added"][0])
    assert work.title == "Renamed"
    assert all((work.cover, added.cover, zelda.cover_override))
    assert (release.cover_source, added.cover_source) == ("thegamesdb", "upload")

    # One picture is no good: nothing changes, and the covers there are stay.
    before = (work.cover.name, release.cover.name)
    refused = {
        "work": {"title": "Again", "cover": {"upload": "game"}},
        "releases": [{"id": str(release.pk), "cover": {"upload": "box"}}],
    }
    assert _send(api, url, refused, game=_picture(), box=b"no picture").status_code == 400
    assert _send(api, url, refused, game=_picture()).status_code == 400  # one is missing
    both = {"work": {"cover": {"upload": "game", "token": token}}}
    assert _send(api, url, both, game=_picture()).status_code == 422
    for entry in (work, release):
        entry.refresh_from_db()
    assert (work.title, work.cover.name, release.cover.name) == ("Renamed", *before)
    assert work.cover.storage.exists(str(work.cover.name))

    # Without files as before; null takes a cover away, left out it stays.
    removed = {
        "work": {"cover": None},
        "releases": [{"id": str(release.pk), "cover": None}],
        "items": [{"id": str(zelda.pk), "notes": "x"}],
    }
    assert api.patch(url, removed).status_code == 200
    for entry in (work, release, zelda):
        entry.refresh_from_db()
    assert [bool(f) for f in (work.cover, release.cover, zelda.cover_override)] == [0, 0, 1]
    assert api.patch(url, {"items": [{"id": str(zelda.pk), "cover": None}]}).status_code == 200
    zelda.refresh_from_db()
    assert not zelda.cover_override


def test_covers_need_the_right_to_change_the_entry(
    other_api: Any, other: User, zelda: Item, settings: Any, tmp_path: Any,
    monkeypatch: pytest.MonkeyPatch,
) -> None:  # fmt: skip
    settings.MEDIA_ROOT = tmp_path
    LibraryMember.objects.create(library=zelda.library, user=other, role=Role.EDITOR)
    monkeypatch.setattr(covers, "fetch", lambda token: (_picture(), "image/png"))
    token = encrypt(json.dumps({"source": "igdb", "url": "https://x.example/c.png"}))
    url = f"/editor/{zelda.release.work_id}"
    box = {"releases": [{"id": str(zelda.release_id), "cover": {"upload": "box"}}]}
    assert _send(other_api, url, box, box=_picture()).status_code == 403
    found = {"releases": [{"id": str(zelda.release_id), "cover": {"token": token}}]}
    assert other_api.patch(url, found).status_code == 403
    zelda.release.refresh_from_db()
    assert not zelda.release.cover
    copy = {"items": [{"id": str(zelda.pk), "cover": {"token": token}}]}
    assert other_api.patch(url, copy).status_code == 200
