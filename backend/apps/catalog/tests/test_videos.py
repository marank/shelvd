"""A game's trailers: from the source, by hand, and their stills."""

from collections.abc import Callable
from typing import Any

import httpx
import pytest

from apps.catalog.models import Platform, Release, Work
from apps.catalog.schemas import VideoIn
from apps.catalog.services import videos
from apps.catalog.services.merge import merge_works
from apps.providers.sources.igdb import videos as igdb_videos

ONE, TWO, THREE, FOUR = ("aaaaaaaaaa1", "bbbbbbbbbb2", "cccccccccc3", "dddddddddd4")


@pytest.fixture
def work(make_release: Callable[..., Release], switch: Platform) -> Work:
    return make_release("Zelda", switch).work


def names(work: Work) -> dict[str, tuple[str, str, bool]]:
    return {v.youtube_id: (v.name, v.source, v.hidden) for v in work.videos.all()}


def test_the_sources_videos_are_followed(work: Work) -> None:
    videos.sync(work, "igdb", [(ONE, "Trailer"), (TWO, "Gameplay"), (ONE, "Trailer")])
    videos.set_videos(
        work,
        [
            VideoIn(youtube_id=ONE, name="ignored", hidden=True),
            VideoIn(youtube_id=THREE, name=" Mine "),
        ],
    )
    assert names(work) == {
        ONE: ("Trailer", "igdb", True),
        TWO: ("Gameplay", "igdb", True),  # left out: hidden, or it would come back
        THREE: ("Mine", "manual", False),
    }
    # What an admin added or hid stays, whatever the source says next.
    videos.sync(work, "igdb", [(TWO, "Gameplay Video"), (THREE, "Theirs"), (FOUR, "New")])
    assert names(work) == {
        ONE: ("Trailer", "igdb", True),
        TWO: ("Gameplay Video", "igdb", True),
        THREE: ("Mine", "manual", False),
        FOUR: ("New", "igdb", False),
    }
    videos.sync(work, "igdb", [])
    assert set(names(work)) == {ONE, TWO, THREE}


def test_trailers_come_first(api: Any, work: Work) -> None:
    videos.sync(
        work, "igdb", [(ONE, "Interview"), (TWO, "Gameplay Video"), (THREE, "Launch Trailer")]
    )
    path = f"/catalog/works/{work.pk}"
    shown = api.get(path).json()["videos"]
    assert [v["youtube_id"] for v in shown] == [THREE, TWO, ONE]
    wanted = [{"youtube_id": FOUR, "name": "Own"}, *({"youtube_id": i} for i in (ONE, TWO, THREE))]
    shown = api.patch(path, {"videos": wanted}).json()["videos"]
    assert [v["youtube_id"] for v in shown] == [FOUR, THREE, TWO, ONE]
    shown = api.patch(path, {"videos": wanted[1:]}).json()["videos"]
    assert FOUR not in [v["youtube_id"] for v in shown]
    assert api.patch(path, {"videos": [{"youtube_id": "https://x"}]}).status_code == 422


def test_only_who_may_edit_sets_them(other_api: Any, work: Work) -> None:
    assert other_api.patch(f"/catalog/works/{work.pk}", {"videos": []}).status_code == 403


def test_they_follow_a_merged_game(
    work: Work, make_release: Callable[..., Release], switch: Platform
) -> None:
    target = make_release("Zelda again", switch).work
    videos.sync(work, "igdb", [(ONE, "Trailer"), (TWO, "Old")])
    videos.sync(target, "igdb", [(TWO, "Kept")])
    merge_works(work, target)
    assert {i: name for i, (name, _s, _h) in names(target).items()} == {ONE: "Trailer", TWO: "Kept"}


def test_igdb_names_youtube_ids_only() -> None:
    game = {"videos": [{"video_id": ONE, "name": "Trailer"}, {"video_id": "../x"}, {"name": "?"}]}
    assert igdb_videos(game) == [(ONE, "Trailer")]
    assert igdb_videos({}) == []


def answer(status: int, ctype: str = "image/jpeg") -> Callable[..., httpx.Response]:
    request = httpx.Request("GET", "https://example.invalid")
    return lambda *a, **k: httpx.Response(
        status, content=b"jpeg", headers={"content-type": ctype}, request=request
    )


def test_stills_come_through_the_server(
    api: Any, anon_api: Any, work: Work, monkeypatch: pytest.MonkeyPatch
) -> None:
    videos.sync(work, "igdb", [(ONE, "Trailer")])
    path = f"/catalog/videos/{work.videos.get().pk}/image"
    monkeypatch.setattr("httpx.get", answer(200))
    found = api.get(path)
    assert (found.content, found["Content-Type"]) == (b"jpeg", "image/jpeg")
    assert "private" in found["Cache-Control"]
    assert anon_api.get(path).status_code == 401
    # Taken down, or something that isn't a picture.
    for reply in (answer(404), answer(200, "text/html")):
        monkeypatch.setattr("httpx.get", reply)
        assert api.get(path).status_code == 404

    def fails(*args: Any, **kwargs: Any) -> httpx.Response:
        raise httpx.ConnectError("no network")

    monkeypatch.setattr("httpx.get", fails)
    assert api.get(path).status_code == 502
