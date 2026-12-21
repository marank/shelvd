import datetime
import importlib
from collections.abc import Callable
from typing import Any

from apps.accounts.models import User
from apps.catalog.models import Platform, Release, Work
from apps.catalog.services.merge import merge_works
from apps.collection.models import Item, Library, LibraryMember
from apps.play.models import PlayState
from apps.play.services.states import note_played


def titles(response: Any) -> list[str]:
    assert response.status_code == 200, response.json()
    return [item["title"] for item in response.json()["items"]]


def test_a_status_per_game_and_platform(
    api: Any, make_release: Callable[..., Release], switch: Platform, nds: Platform
) -> None:
    work = make_release("Rayman Legends", switch).work
    path = f"/play/{work.pk}"
    assert api.get("/play", {"work": str(work.pk)}).json() == []

    body = {"status": "finished", "completed": True, "finished_on": "2026-03-01"}
    done = api.put(f"{path}/{nds.pk}", body)
    assert done.status_code == 200, done.json()
    assert done.json()["platform"]["name"] == nds.name
    assert done.json()["completed"] is True
    assert done.json()["manual"] is True
    api.put(f"{path}/{switch.pk}", {"status": "started"})
    listed = api.get("/play", {"work": str(work.pk)}).json()
    assert {(s["platform"]["id"], s["status"]) for s in listed} == {
        (str(nds.pk), "finished"),
        (str(switch.pk), "started"),
    }

    # 100 % and the day belong to a finished game only.
    paused = api.put(f"{path}/{nds.pk}", {"status": "paused", "completed": True}).json()
    assert (paused["status"], paused["completed"], paused["finished_on"]) == ("paused", False, None)
    assert PlayState.objects.count() == 2

    assert api.delete(f"{path}/{nds.pk}").status_code == 204
    assert [s["status"] for s in api.get("/play", {"work": str(work.pk)}).json()] == ["started"]
    unknown = "00000000-0000-0000-0000-000000000000"
    assert api.put(f"{path}/{unknown}", {"status": "started"}).status_code == 404
    assert api.put(f"{path}/{switch.pk}", {"status": "playing"}).status_code == 422


def test_everyone_has_their_own(
    api: Any, other_api: Any, other: User, library: Library, stocked: dict[str, Item]
) -> None:
    LibraryMember.objects.create(library=library, user=other, role="viewer")
    zelda = stocked["zelda"].release
    api.put(f"/play/{zelda.work_id}/{zelda.platform_id}", {"status": "finished"})

    assert other_api.get("/play", {"work": str(zelda.work_id)}).json() == []
    items = f"/libraries/{library.pk}/items"
    mine = {i["title"]: i["played"]["status"] for i in api.get(items).json()["items"]}
    theirs = {i["title"]: i["played"]["status"] for i in other_api.get(items).json()["items"]}
    assert mine["Zelda: Breath of the Wild"] == "finished"
    assert set(theirs.values()) == {"unplayed"}
    one = f"{items}/{stocked['zelda'].pk}"
    assert api.get(one).json()["played"]["status"] == "finished"
    assert other_api.get(f"/items/{stocked['zelda'].pk}").json()["played"]["status"] == "unplayed"
    # A viewer filters by their own status too.
    assert titles(other_api.get(items, {"where": "play.status=finished"})) == []


def test_fields_filter_group_and_sort(
    api: Any,
    library: Library,
    stocked: dict[str, Item],
    make_release: Callable[..., Release],
    nds: Platform,
) -> None:
    zelda, sonic = stocked["zelda"].release, stocked["sonic"].release
    api.put(
        f"/play/{zelda.work_id}/{zelda.platform_id}",
        {"status": "finished", "finished_on": "2026-02-02"},
    )
    api.put(f"/play/{sonic.work_id}/{sonic.platform_id}", {"status": "paused"})
    # The same game on another platform: untouched there, finished somewhere.
    port = Release.objects.create(work=zelda.work, platform=nds, region="pal")
    Item.objects.create(library=library, release=port)

    items, tree = f"/libraries/{library.pk}/items", f"/libraries/{library.pk}/tree"
    assert titles(api.get(items, {"where": "play.status=paused|dropped"})) == ["Sonic Rush"]
    assert titles(api.get(items, {"filter": "play.status:unplayed"})) == [
        "Mario Kart 8 Deluxe",
        "Zelda: Breath of the Wild",
    ]
    assert titles(api.get(items, {"where": "play.anywhere=unplayed"})) == ["Mario Kart 8 Deluxe"]
    assert titles(api.get(items, {"where": "play.finished>=2026-01-01"})) == [
        "Zelda: Breath of the Wild"
    ]
    assert titles(api.get(items, {"sort": "-play.status,game.title"}))[:2] == [
        "Zelda: Breath of the Wild",
        "Sonic Rush",
    ]
    nodes = api.get(tree, {"group_by": "play.status"}).json()["nodes"]
    assert [(n["key"], n["count"]) for n in nodes] == [
        ("unplayed", 2),
        ("paused", 1),
        ("finished", 1),
    ]
    sections = api.get(items, {"section": "play.anywhere"}).json()["sections"]
    assert [(s["key"], s["count"]) for s in sections] == [
        ("unplayed", 1),
        ("paused", 1),
        ("finished", 2),
    ]
    port_item = next(
        i
        for i in api.get(items).json()["items"]
        if i["release"]["platform"]["id"] == str(nds.pk) and i["title"].startswith("Zelda")
    )
    assert port_item["played"] == {
        "status": "unplayed",
        "completed": False,
        "finished_on": None,
        "anywhere": "finished",
        "rating": None,
    }


def test_play_time_starts_an_unplayed_game_only(
    user: User, make_release: Callable[..., Release], switch: Platform, nds: Platform, api: Any
) -> None:
    work = make_release("Tetris", switch).work
    noted = note_played(user, work, switch)
    assert (noted.status, noted.manual) == ("started", False)

    # What the person said stays, whatever play time says.
    api.put(f"/play/{work.pk}/{switch.pk}", {"status": "dropped"})
    api.put(f"/play/{work.pk}/{nds.pk}", {"status": "unplayed"})
    assert note_played(user, work, switch).status == "dropped"
    assert note_played(user, work, nds).status == "unplayed"
    assert PlayState.objects.filter(manual=True).count() == 2


def test_states_follow_a_merged_game(user: User, other: User, switch: Platform) -> None:
    source, target = Work.objects.create(title="Old"), Work.objects.create(title="New")
    PlayState.objects.create(user=user, work=source, platform=switch, status="finished")
    PlayState.objects.create(user=user, work=target, platform=switch, status="started")
    PlayState.objects.create(user=other, work=source, platform=switch, status="paused")
    kept = PlayState.objects.create(
        user=other, work=target, platform=switch, status="finished",
        finished_on=datetime.date(2026, 1, 1),
    )  # fmt: skip
    extra = Platform.objects.exclude(pk=switch.pk).order_by("name").first()
    assert extra is not None
    PlayState.objects.create(user=user, work=source, platform=extra, status="dropped")

    merge_works(source, target)
    states = {
        (s.user.get_username(), s.platform_id): s.status
        for s in PlayState.objects.filter(work=target)
    }
    assert states == {
        ("alice", switch.pk): "finished",
        ("bob", switch.pk): "finished",
        ("alice", extra.pk): "dropped",
    }
    assert PlayState.objects.count() == 3
    assert PlayState.objects.filter(pk=kept.pk).exists()


def test_saved_views_follow_the_old_field() -> None:
    migration = importlib.import_module("apps.collection.migrations.0013_play_states")
    assert migration._condition("copy.progress=playing|completed|finished") == (
        "play.status=started|finished"
    )
    assert migration._condition("copy.progress!=abandoned") == "play.status!=dropped"
    assert migration._condition("copy.progress?") == "play.status?"
    assert migration._condition("copy.notes~x") == "copy.notes~x"
    assert migration._sort("-copy.progress,game.title") == "-play.status,game.title"
