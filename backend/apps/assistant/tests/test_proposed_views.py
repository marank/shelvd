"""A saved view proposed by a model: shown to the person, added when they apply it."""

from typing import Any

import pytest

from apps.accounts.models import User
from apps.assistant.models import ChangeSet
from apps.assistant.services import tools
from apps.assistant.services.tools import Context, ToolError
from apps.catalog.models import WorkFact
from apps.collection.models import Item, Library, LibraryMember, SavedView
from apps.play.models import PlayState


@pytest.fixture
def ctx(user: User, library: Library) -> Context:
    return Context(user, [library], base_url="https://shelvd.test")


def propose(ctx: Context, **view: Any) -> dict[str, Any]:
    return tools.call(ctx, "propose_changes", {"view": view})


def unclear(ctx: Context, **view: Any) -> str:
    with pytest.raises(ToolError) as caught:
        propose(ctx, **view)
    assert not ChangeSet.objects.exists()
    return str(caught.value)


def test_a_view_is_proposed_shown_and_added(
    api: Any, ctx: Context, user: User, stocked: dict[str, Item]
) -> None:
    kart, zelda, sonic = stocked["mk8"], stocked["zelda"], stocked["sonic"]
    WorkFact.objects.create(work=zelda.release.work, source="igdb", values={"main": 50})
    WorkFact.objects.create(work=sonic.release.work, source="igdb", values={"main": 6})
    PlayState.objects.create(
        user=user, work=kart.release.work, platform=kart.release.platform, status="finished"
    )
    made = propose(
        ctx,
        name=" Short and unplayed ",
        filters=[
            {"field": "play.anywhere", "op": "one_of", "values": ["unplayed"]},
            {"field": "game.time_main", "op": "at_most", "values": ["10"]},
            {"field": "game.title", "op": "not_contains", "values": ["demo"]},
            {"field": "platform.name", "op": "present"},
        ],
        sort=["game.time_main", "-game.title"],
        group_by=["platform.name"],
        layout="list",
    )
    # The model learns that it is proposed, not what it finds.
    assert made["view"] == {"name": "Short and unplayed", "filters": 4}
    assert (made["total"], made["changes"]) == (0, [])
    assert not SavedView.objects.exists()

    seen = api.get(f"/assistant/changes/{made['proposal_id']}").json()
    assert seen["entries"] == []
    assert seen["view"] == {
        "name": "Short and unplayed",
        "filters": [
            {
                "field": "play.anywhere",
                "op": "=",
                "values": [seen["view"]["filters"][0]["values"][0]],
            },
            {"field": "game.time_main", "op": "<=", "values": ["10"]},
            {"field": "game.title", "op": "!~", "values": ["demo"]},
            {"field": "platform.name", "op": "?", "values": []},
        ],
        "match": "all",
        "sort": ["game.time_main", "-game.title"],
        "group_by": ["platform.name"],
        "layout": "list",
        "count": 1,
        "overview_id": None,
    }
    [row] = api.get("/assistant/changes").json()
    assert (row["view"], row["total"]) == ("Short and unplayed", 0)

    applied = api.post(
        f"/assistant/changes/{made['proposal_id']}/apply", {"version": seen["version"]}
    )
    assert applied.status_code == 200, applied.content
    view = SavedView.objects.get()
    assert applied.json()["view"]["overview_id"] == str(view.pk)
    assert (view.user, view.library, view.name) == (user, kart.library, "Short and unplayed")
    assert (view.sort, view.group_by, view.layout) == (
        "game.time_main,-game.title",
        ["platform.name"],
        "list",
    )
    # It works as a view made by hand does.
    path = f"/libraries/{view.library_id}/items"
    found = api.get(path, {"where": view.filters, "match": view.match}).json()["items"]
    assert [item["title"] for item in found] == [sonic.release.work.title]


def test_names_become_the_keys_views_filter_by(
    api: Any, ctx: Context, stocked: dict[str, Item]
) -> None:
    made = propose(
        ctx,
        name="Racing or on the DS",
        match="any",
        filters=[
            {"field": "game.genres", "op": "one_of", "values": ["racing"]},
            {"field": "platform.name", "op": "one_of", "values": ["Nintendo DS"]},
        ],
    )
    seen = api.get(f"/assistant/changes/{made['proposal_id']}").json()
    assert [f["values"] for f in seen["view"]["filters"]] == [["Racing"], ["Nintendo DS"]]
    assert seen["view"]["count"] == 2
    api.post(f"/assistant/changes/{made['proposal_id']}/apply", {"version": seen["version"]})
    view = SavedView.objects.get()
    assert view.match == "any"
    assert view.filters[0] == f"game.genres={stocked['mk8'].release.work.genres.get().pk}"


def test_what_is_no_view_comes_back(ctx: Context, stocked: dict[str, Item]) -> None:
    by = {"name": "x"}
    genre = {"field": "game.genres", "op": "one_of"}
    assert 'No game.genres "Jazz"' in unclear(ctx, **by, filters=[{**genre, "values": ["Jazz"]}])
    assert "needs a value" in unclear(ctx, **by, filters=[genre])
    number = {"field": "game.time_main", "op": "at_most", "values": ["short"]}
    assert "a number or a date" in unclear(ctx, **by, filters=[number])
    assert "can't sort by" in unclear(ctx, **by, sort=["game.mood"])
    assert "can't group by" in unclear(ctx, **by, group_by=["game.title"])
    with pytest.raises(ToolError, match="Nothing to propose"):
        tools.call(ctx, "propose_changes", {})


@pytest.mark.parametrize(
    "field", ["owner.name", "location.room", "loan.to", "copy.price", "copy.notes", "game.mood"]
)
def test_nothing_about_people_places_and_money(
    ctx: Context, stocked: dict[str, Item], field: str
) -> None:
    said = unclear(ctx, name="x", filters=[{"field": field, "op": "present"}])
    assert "can't filter by" in said
    assert "can't sort by" in unclear(ctx, name="x", sort=["copy.value"])
    assert "can't group by" in unclear(ctx, name="x", group_by=["owner.name"])


def test_changes_and_a_view_in_one_and_what_is_unticked(
    api: Any, ctx: Context, stocked: dict[str, Item]
) -> None:
    kart = stocked["mk8"]
    change = {"game_ids": [str(kart.release.work_id)], "set": {"notes": "Boxed"}}
    said = {"changes": [change], "view": {"name": "All"}}
    made = tools.call(ctx, "propose_changes", said)
    seen = api.get(f"/assistant/changes/{made['proposal_id']}").json()
    assert (len(seen["entries"]), seen["view"]["count"]) == (1, 3)
    path = f"/assistant/changes/{made['proposal_id']}/apply"
    # Neither of the two: nothing to do.
    skipped = {"version": seen["version"], "skip": [seen["entries"][0]["id"]], "skip_view": True}
    assert api.post(path, skipped).status_code == 400
    done = api.post(path, {"version": seen["version"], "skip_view": True}).json()
    assert (done["status"], done["view"]) == ("applied", None)
    assert not SavedView.objects.exists()
    kart.refresh_from_db()
    assert kart.notes == "Boxed"


def test_somebody_who_only_looks_gets_their_view(
    other: User, other_api: Any, library: Library, stocked: dict[str, Item]
) -> None:
    LibraryMember.objects.create(library=library, user=other, role="viewer")
    made = propose(Context(other, [library]), name="Mine")
    seen = other_api.get(f"/assistant/changes/{made['proposal_id']}").json()
    path = f"/assistant/changes/{made['proposal_id']}/apply"
    assert other_api.post(path, {"version": seen["version"]}).status_code == 200
    assert SavedView.objects.get().user == other
    # A discarded one leaves nothing.
    again = propose(Context(other, [library]), name="Another")
    assert other_api.post(f"/assistant/changes/{again['proposal_id']}/discard").status_code == 204
    assert ChangeSet.objects.get(pk=again["proposal_id"]).view is None
