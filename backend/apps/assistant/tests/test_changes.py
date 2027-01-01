"""Proposing changes as a model would, and applying them as the person."""

import json
from collections.abc import Callable
from typing import Any

import pytest

from apps.accounts.models import User
from apps.assistant.models import ChangeSet
from apps.assistant.services import tools
from apps.assistant.services.changes.fields import read_period, write_period
from apps.assistant.services.tools import Context, ToolError
from apps.catalog.models import Company, Platform, Release
from apps.collection.models import Item, Library, LibraryMember, Location, Person
from apps.play.models import PlayState, WorkRating

Make = Callable[..., Release]


@pytest.fixture
def admin(user: User) -> User:
    user.is_staff = True
    user.save()
    return user


@pytest.fixture
def ctx(admin: User, library: Library) -> Context:
    return Context(admin, [library], base_url="https://shelvd.test")


@pytest.fixture
def plain(other: User, library: Library) -> Context:
    """An editor of the library who is no admin."""
    other.is_staff = False
    other.save()
    LibraryMember.objects.create(library=library, user=other, role="editor")
    return Context(other, [library])


def propose(ctx: Context, *changes: dict[str, Any], **more: Any) -> dict[str, Any]:
    return tools.call(ctx, "propose_changes", {"changes": list(changes), **more})


def unclear(ctx: Context, *changes: dict[str, Any], **more: Any) -> str:
    with pytest.raises(ToolError) as caught:
        propose(ctx, *changes, **more)
    assert not ChangeSet.objects.exists()
    return str(caught.value)


def game(item: Item) -> str:
    return str(item.release.work_id)


def shown(api: Any, proposal: dict[str, Any]) -> dict[str, Any]:
    response = api.get(f"/assistant/changes/{proposal['proposal_id']}")
    assert response.status_code == 200, response.content
    result: dict[str, Any] = response.json()
    return result


def press_apply(api: Any, seen: dict[str, Any], **more: Any) -> Any:
    return api.post(f"/assistant/changes/{seen['id']}/apply", {"version": seen["version"], **more})


def test_a_publisher_as_somebody_types_it(api: Any, ctx: Context, stocked: dict[str, Item]) -> None:
    rare = Company.objects.create(name="Super Rare Games")
    sonic = stocked["sonic"]
    made = propose(ctx, {"game_ids": [game(sonic)], "set": {"publisher": "superraregames"}})
    assert made["review_at"] == f"https://shelvd.test/assistant/changes/{made['proposal_id']}"
    assert made["changes"][0]["fields"] == {
        "publisher": {"from": ["Sega"], "to": ["Super Rare Games"]}
    }
    sonic.release.refresh_from_db()
    assert sonic.release.publisher != rare  # nothing has happened yet

    seen = shown(api, made)
    assert (seen["status"], seen["entries"][0]["level"]) == ("open", "release")
    assert seen["entries"][0]["fields"] == [
        {
            "name": "publisher",
            "old": [{"name": "Sega", "is_new": False}],
            "new": [{"name": "Super Rare Games", "is_new": False}],
        }
    ]
    done = press_apply(api, seen)
    assert done.status_code == 200, done.content
    # Shown afterwards as it was when applied; a second click finds it done.
    assert done.json()["status"] == "applied"
    assert done.json()["entries"] == seen["entries"]
    sonic.release.refresh_from_db()
    assert sonic.release.publisher == rare
    assert press_apply(api, seen).status_code == 409


def test_an_owner_without_giving_names_away(
    api: Any, ctx: Context, library: Library, stocked: dict[str, Item]
) -> None:
    robin = Person.objects.create(library=library, name="Robin Müller")
    Person.objects.create(library=library, name="Anna Alt")
    Person.objects.create(library=library, name="Anna Neu")
    kart = {"game_ids": [game(stocked["mk8"])]}

    said = unclear(ctx, {**kart, "set": {"owner": "anna"}})
    assert "More than one person" in said
    assert "Alt" not in said
    said = unclear(ctx, {**kart, "set": {"owner": "Jens"}})
    assert "new_names" in said
    assert "Robin" not in said
    assert "which person here is the user" in unclear(ctx, {**kart, "set": {"owner": "me"}})

    made = propose(ctx, {**kart, "set": {"owner": "robin"}})
    assert "Müller" not in json.dumps(made, ensure_ascii=False)
    press_apply(api, shown(api, made))
    stocked["mk8"].refresh_from_db()
    assert stocked["mk8"].owner == robin
    # That it is so already isn't told either; the person sees there is nothing left.
    again = propose(ctx, {**kart, "set": {"owner": "robin"}})
    assert shown(api, again)["entries"] == []
    assert press_apply(api, shown(api, again)).status_code == 400

    # Somebody new, once the person agreed: added once for all the copies, and only then.
    made = propose(
        ctx,
        {"game_ids": [game(stocked["mk8"]), game(stocked["zelda"])], "set": {"owner": "Jens"}},
        new_names=["jens"],
    )
    seen = shown(api, made)
    assert seen["entries"][0]["fields"][0]["new"] == [{"name": "Jens", "is_new": True}]
    assert not Person.objects.filter(name="Jens").exists()
    assert press_apply(api, seen).status_code == 200
    assert Person.objects.get(name="Jens").pk == Item.objects.get(pk=stocked["zelda"].pk).owner_id


def test_unknown_names_come_back_with_similar_ones(ctx: Context, stocked: dict[str, Item]) -> None:
    sonic = {"game_ids": [game(stocked["sonic"])]}
    said = unclear(
        ctx,
        {**sonic, "set": {"publisher": "Nintedno", "platform": "Swich"}},
        {**sonic, "set": {"release_date": "spring", "modes": ["Koop"]}},
        {**sonic, "set": {"first_release_date": "2017-13-01"}},
    )
    assert '"Nintendo"' in said
    assert "Ask the person" in said
    assert "No platform" in said
    assert "not a date" in said
    assert 'first_release_date: "2017-13-01"' in said
    assert "not used yet" in said


def test_which_of_several_is_asked(
    api: Any, ctx: Context, library: Library, stocked: dict[str, Item], nds: Platform
) -> None:
    kart = stocked["mk8"]
    port = Release.objects.create(work=kart.release.work, platform=nds, region="na")
    second = Item.objects.create(library=library, release=port)
    change = {"game_ids": [game(kart)], "set": {"condition": "good"}}
    said = unclear(ctx, change)
    assert str(second.pk) in said
    assert nds.name in said
    assert "several releases" in unclear(ctx, {**change, "set": {"publisher": "Sega"}})

    assert propose(ctx, {**change, "platforms": [nds.name]})["total"] == 1
    assert propose(ctx, {**change, "copy_ids": [str(second.pk)]})["total"] == 1
    assert propose(ctx, {**change, "all_copies": True})["total"] == 2
    # A copy that was sold isn't meant when there is another.
    Item.objects.filter(pk=second.pk).update(status="sold")
    made = propose(ctx, change)
    assert [entry["id"] for entry in shown(api, made)["entries"]] == [str(kart.pk)]


def test_many_games_at_once_and_leaving_some_out(
    api: Any, ctx: Context, library: Library, stocked: dict[str, Item], switch: Platform
) -> None:
    attic = Location.objects.create(library=library, name="Attic")
    shelf = Location.objects.create(library=library, name="Shelf", parent=attic)
    room = Location.objects.create(library=library, name="Living room")
    Location.objects.create(library=library, name="Shelf", parent=room)
    here = {"matching": {"platforms": [switch.name]}}
    assert "More than one place" in unclear(ctx, {**here, "set": {"location": "shelf"}})
    made = propose(
        ctx,
        {
            **here,
            "set": {"location": "living room shelf", "purchase_price": 12.5},
            "add": {"tags": ["signed"]},
        },
    )
    seen = shown(api, made)
    assert len(seen["entries"]) == 2
    skipped = str(stocked["zelda"].pk)
    done = press_apply(api, seen, skip=[skipped])
    assert [entry["id"] for entry in done.json()["entries"]] == [str(stocked["mk8"].pk)]
    kart, zelda = (Item.objects.get(pk=stocked[name].pk) for name in ("mk8", "zelda"))
    assert kart.location is not None
    assert kart.location.parent == room
    assert kart.location != shelf
    assert (str(kart.purchase_price), [t.name for t in kart.tags.all()]) == ("12.50", ["signed"])
    assert zelda.location is None


def test_a_platform_means_exactly_that_one(
    api: Any, ctx: Context, library: Library, stocked: dict[str, Item], make_release: Make
) -> None:
    newer = Platform.objects.get(name="Nintendo Switch 2")
    Item.objects.create(library=library, release=make_release("Bananza", newer))
    change = {"matching": {"platforms": ["Switch"]}, "set": {"format": "digital"}}
    shown_titles = {entry["title"] for entry in shown(api, propose(ctx, change))["entries"]}
    assert shown_titles == {"Mario Kart 8 Deluxe", "Zelda: Breath of the Wild"}
    ChangeSet.objects.all().delete()
    change["matching"] = {"platforms": ["Switch"], "query": "Bananza"}
    assert "No game matches" in unclear(ctx, change)


def test_every_kind_of_field(api: Any, ctx: Context, stocked: dict[str, Item]) -> None:
    zelda = stocked["zelda"]
    made = propose(
        ctx,
        {
            "game_ids": [game(zelda)],
            "set": {
                "title": "Breath of the Wild",
                "series": ["Zelda"],
                "first_release_date": "2017-q1",
                "modes": ["Single player"],
                "edition": "Limited Edition",
                "region": "jp",
                "release_date": "2017-q1",
                "release_number": 7,
                "completeness": "complete",
                "acquired_on": "2020-01-02",
            },
            "add": {"genres": ["Action", "RPG"]},
            "remove": {"genres": ["adventure"], "developers": ["Nintendo EPD"]},
            "clear": ["publisher", "notes"],
        },
        new_names=["Zelda", "Action", "Single player"],
    )
    done = press_apply(api, shown(api, made))
    assert done.status_code == 200, done.content
    item = Item.objects.get(pk=zelda.pk)
    release, work = item.release, item.release.work
    assert (work.title, work.game_modes) == ("Breath of the Wild", ["single_player"])
    assert sorted(genre.name for genre in work.genres.all()) == ["Action", "RPG"]
    assert [series.name for series in work.series.all()] == ["Zelda"]
    assert not work.developers.exists()
    assert release.publisher is None
    assert (release.edition, release.region, release.release_number) == ("Limited Edition", "jp", 7)
    assert write_period(work.first_release_precision, work.first_release_date) == "2017-Q1"
    assert write_period(release.release_precision, release.release_date) == "2017-Q1"
    assert (item.completeness, str(item.acquired_on), item.notes) == ("complete", "2020-01-02", "")


@pytest.mark.parametrize("text", ["2017-04-28", "2017-04", "2017-Q3", "2017-H2", "2017", "tba"])
def test_release_dates_read_as_they_are_written(text: str) -> None:
    precision, start = read_period(text)
    assert write_period(precision, start) == text


def test_the_catalog_takes_an_admin(
    other_api: Any, api: Any, plain: Context, library: Library, stocked: dict[str, Item]
) -> None:
    kart = {"game_ids": [game(stocked["mk8"])]}
    assert "only admins" in unclear(plain, {**kart, "set": {"publisher": "Sega"}})
    assert "only admins" in unclear(plain, {**kart, "set": {"title": "Kart", "notes": "x"}})
    made = propose(plain, {**kart, "set": {"notes": "Mine"}})
    assert "review_at" not in made
    seen = shown(other_api, made)
    # Nobody else's to see or apply, admin or not.
    assert api.get(f"/assistant/changes/{seen['id']}").status_code == 404
    assert press_apply(api, seen).status_code == 404

    # Rights are looked at again when it is applied.
    LibraryMember.objects.filter(library=library).update(role="viewer")
    assert press_apply(other_api, seen).status_code == 403
    assert other_api.get(f"/assistant/changes/{seen['id']}").status_code == 403
    ChangeSet.objects.all().delete()
    said = unclear(plain, {**kart, "set": {"owner": "Robin"}})
    assert "only look" in said
    assert "called" not in said


def test_a_former_admin_can_no_longer_apply(
    api: Any, ctx: Context, admin: User, stocked: dict[str, Item]
) -> None:
    made = propose(ctx, {"game_ids": [game(stocked["sonic"])], "set": {"publisher": "Nintendo"}})
    seen = shown(api, made)
    admin.is_staff = False
    admin.save()
    assert press_apply(api, seen).status_code == 403
    assert ChangeSet.objects.get().status == "open"


def test_what_changed_meanwhile_is_shown_again(
    api: Any, ctx: Context, stocked: dict[str, Item]
) -> None:
    sonic = stocked["sonic"]
    made = propose(ctx, {"game_ids": [game(sonic)], "set": {"edition": "Classics", "notes": "New"}})
    seen = shown(api, made)
    Item.objects.filter(pk=sonic.pk).update(notes="Typed by hand")
    assert press_apply(api, seen).status_code == 409
    fresh = shown(api, made)
    old = {f["name"]: f["old"] for entry in fresh["entries"] for f in entry["fields"]}
    assert old["notes"] == [{"name": "Typed by hand", "is_new": False}]
    assert press_apply(api, fresh).status_code == 200


def test_discarded_or_replaced(api: Any, ctx: Context, stocked: dict[str, Item]) -> None:
    sonic = {"game_ids": [game(stocked["sonic"])]}
    first = propose(ctx, {**sonic, "set": {"edition": "Clasics"}})
    second = propose(ctx, {**sonic, "set": {"edition": "Classics"}}, replaces=first["proposal_id"])
    assert shown(api, first)["status"] == "discarded"
    url = f"/assistant/changes/{second['proposal_id']}/discard"
    assert api.post(url).status_code == 204
    assert api.post(url).status_code == 409


def test_calls_that_make_no_sense(ctx: Context, stocked: dict[str, Item]) -> None:
    sonic, zelda = game(stocked["sonic"]), game(stocked["zelda"])
    assert "nothing to change" in unclear(ctx, {"game_ids": [sonic]})
    assert "Say which games" in unclear(ctx, {"set": {"edition": "x"}})
    assert "No game matches" in unclear(
        ctx, {"matching": {"query": "nothing like it"}, "set": {"edition": "x"}}
    )
    assert "Not in" in unclear(
        ctx, {"game_ids": ["00000000-0000-0000-0000-000000000000"], "set": {"edition": "x"}}
    )
    assert "is not there on" in unclear(
        ctx, {"game_ids": [sonic], "platforms": ["Switch"], "set": {"edition": "x"}}
    )
    assert "one entry at a time" in unclear(
        ctx, {"game_ids": [sonic, zelda], "set": {"title": "Same"}}
    )
    twice = {"game_ids": [sonic], "set": {"edition": "x"}}
    assert "more than once" in unclear(ctx, twice, twice)
    assert "already" in unclear(ctx, {"game_ids": [sonic], "set": {"publisher": "sega"}})
    assert '"clear"' in unclear(ctx, {"game_ids": [sonic], "set": {"edition": " "}})


def test_covers_and_badges_are_no_change(api: Any, ctx: Context, stocked: dict[str, Item]) -> None:
    kart = stocked["mk8"]
    made = propose(
        ctx, {"game_ids": [game(kart)], "set": {"publisher": "Sega", "summary": "Karts."}}
    )
    seen = shown(api, made)
    looks = {entry["level"]: (entry["cover_url"], entry["badge"]) for entry in seen["entries"]}
    assert looks["work"] == (None, None)
    assert looks["release"][1]["name"] == "Nintendo Switch"
    [listed] = api.get("/assistant/changes").json()
    assert set(listed["fields"]) == {"summary_de", "publisher"}  # the person's language
    assert (len(listed["games"]), listed["more_games"]) == (1, 0)

    # A cover that comes in between doesn't make the person check everything again.
    Release.objects.filter(pk=kart.release_id).update(
        cover="covers/kart.jpg", cover_width=10, cover_height=14
    )
    assert shown(api, made)["entries"][0]["cover_url"].endswith("covers/kart.jpg")
    done = press_apply(api, seen)
    assert done.status_code == 200
    assert "cover_url" not in ChangeSet.objects.get().applied[0]
    # It can still be looked at when the game is gone.
    kart.delete()
    kart.release.work.delete()
    assert shown(api, made)["entries"][0]["cover_url"] is None


def test_the_list_of_proposals(
    api: Any, other_api: Any, ctx: Context, plain: Context, stocked: dict[str, Item]
) -> None:
    def listed(client: Any) -> list[tuple[str, int, list[str]]]:
        rows = client.get("/assistant/changes").json()
        assert client.get("/assistant/changes/count").json() == {
            "count": sum(row["status"] == "open" for row in rows)
        }
        return [
            (row["status"], row["total"], [game["title"] for game in row["games"]]) for row in rows
        ]

    assert listed(api) == []
    sonic, kart = stocked["sonic"], stocked["mk8"]
    first = propose(ctx, {"game_ids": [game(sonic)], "set": {"notes": "One"}})
    second = propose(ctx, {"game_ids": [game(kart)], "set": {"notes": "Two"}})
    third = propose(ctx, {"game_ids": [game(kart)], "set": {"notes": "Three"}})
    kart_title, sonic_title = kart.display_title, sonic.display_title
    assert listed(api) == [("open", 1, [kart_title])] * 2 + [("open", 1, [sonic_title])]

    # Applied ones stay below, discarded ones go.
    assert press_apply(api, shown(api, second)).status_code == 200
    assert api.post(f"/assistant/changes/{third['proposal_id']}/discard").status_code == 204
    assert listed(api) == [("open", 1, [sonic_title]), ("applied", 1, [kart_title])]
    # Nothing left to do, but still waiting to be dismissed.
    sonic.notes = "One"
    sonic.save()
    assert listed(api)[0] == ("open", 0, [])
    assert shown(api, first)["entries"] == []

    # Everybody sees their own, and none of a library they may no longer edit.
    assert listed(other_api) == []
    propose(plain, {"game_ids": [game(kart)], "set": {"notes": "Theirs"}})
    assert len(listed(other_api)) == 1
    LibraryMember.objects.filter(user=plain.user).update(role="viewer")
    assert listed(other_api) == []


def test_play_status_and_rating_are_proposed_like_the_rest(
    api: Any, ctx: Context, admin: User, stocked: dict[str, Item], switch: Platform
) -> None:
    zelda = stocked["zelda"].release.work
    done = {"play_status": "finished", "finished_on": "2026-12-01", "completed_100_percent": True}
    made = propose(ctx, {"game_ids": [str(zelda.pk)], "set": {**done, "my_rating": 9}})
    # The model is told old and new, as the other tools tell both too.
    assert made["changes"] == [
        {
            "title": zelda.title,
            "level": "the person's own play status",
            "which": "Nintendo Switch",
            "fields": {
                "play_status": {"from": ["unplayed"], "to": ["finished"]},
                "finished_on": {"from": [], "to": ["2026-12-01"]},
                "completed_100_percent": {"from": [], "to": ["yes"]},
            },
        },
        {
            "title": zelda.title,
            "level": "the person's own rating",
            "fields": {"my_rating": {"from": [], "to": ["9"]}},
        },
    ]
    assert not PlayState.objects.exists()
    assert not WorkRating.objects.exists()
    seen = shown(api, made)
    assert [(e["level"], e["platform"]) for e in seen["entries"]] == [
        ("play", "Nintendo Switch"),
        ("rating", ""),
    ]
    assert seen["entries"][0]["badge"]["name"] == "Nintendo Switch"
    assert press_apply(api, seen).status_code == 200
    state = PlayState.objects.get(user=admin, work=zelda, platform=switch)
    assert (state.status, state.completed, str(state.finished_on), state.manual) == (
        "finished",
        True,
        "2026-12-01",
        True,
    )
    assert WorkRating.objects.get(user=admin, work=zelda).rating == 9

    # Said again it is nothing new; taken back, the entries are gone.
    with pytest.raises(ToolError, match="already"):
        propose(ctx, {"game_ids": [str(zelda.pk)], "set": {"my_rating": 9}})
    back = propose(
        ctx,
        {"game_ids": [str(zelda.pk)], "set": {"play_status": "unplayed"}, "clear": ["my_rating"]},
    )
    assert back["changes"][0]["fields"]["play_status"] == {"from": ["finished"], "to": ["unplayed"]}
    assert press_apply(api, shown(api, back)).status_code == 200
    assert not PlayState.objects.exists()
    assert not WorkRating.objects.exists()


def test_which_platform_was_played_on_is_asked(
    ctx: Context, admin: User, library: Library, stocked: dict[str, Item], nds: Platform
) -> None:
    mk8 = stocked["mk8"].release
    other_box = Release.objects.create(work=mk8.work, platform=nds, region=mk8.region)
    Item.objects.create(library=library, release=other_box)
    started = {"game_ids": [str(mk8.work_id)], "set": {"play_status": "started"}}
    said = unclear(ctx, started)
    assert "several platforms" in said
    assert "Nintendo Switch" in said
    # The rating is the game's: no platform to ask about.
    assert propose(ctx, {"game_ids": [str(mk8.work_id)], "set": {"my_rating": 7}})["total"] == 1
    one = propose(ctx, {**started, "platforms": ["Nintendo DS"]})
    assert [change["which"] for change in one["changes"]] == ["Nintendo DS"]
    assert propose(ctx, {**started, "all_copies": True})["total"] == 2
    # A day or the tick without having finished means nothing.
    with pytest.raises(ToolError, match="finished"):
        propose(ctx, {"game_ids": [game(stocked["zelda"])], "set": {"finished_on": "2026-12-01"}})


def test_somebody_who_only_looks_sets_their_own_status(
    api: Any, other: User, library: Library, stocked: dict[str, Item], switch: Platform
) -> None:
    other.is_staff = False
    other.save()
    LibraryMember.objects.create(library=library, user=other, role="viewer")
    viewer = Context(other, [library])
    zelda = stocked["zelda"].release.work
    assert "only look" in unclear(viewer, {"game_ids": [str(zelda.pk)], "set": {"notes": "x"}})
    made = propose(viewer, {"game_ids": [str(zelda.pk)], "set": {"play_status": "paused"}})
    api.client.force_login(other)
    assert press_apply(api, shown(api, made)).status_code == 200
    # Theirs alone: nobody else's status changed.
    assert list(PlayState.objects.values_list("user__username", "status")) == [("bob", "paused")]


def test_a_status_that_changed_meanwhile_is_shown_again(
    api: Any, ctx: Context, admin: User, stocked: dict[str, Item], switch: Platform
) -> None:
    zelda = stocked["zelda"].release.work
    made = propose(ctx, {"game_ids": [str(zelda.pk)], "set": {"play_status": "started"}})
    seen = shown(api, made)
    PlayState.objects.create(user=admin, work=zelda, platform=switch, status="dropped")
    assert press_apply(api, seen).status_code == 409
    again = shown(api, made)
    assert again["entries"][0]["fields"][0]["old"] == [{"name": "dropped", "is_new": False}]


def test_descriptions_in_both_languages(api: Any, ctx: Context, stocked: dict[str, Item]) -> None:
    kart = stocked["mk8"]
    texts = {"summary_en": "Karts.", "summary_de": "Autos."}
    made = propose(ctx, {"game_ids": [game(kart)], "set": {**texts, "summary": "Ignored."}})
    assert press_apply(api, shown(api, made)).status_code == 200
    kart.release.work.refresh_from_db()
    assert kart.release.work.summaries == {"de": "Autos.", "en": "Karts."}
    made = propose(ctx, {"game_ids": [game(kart)], "clear": ["summary_en"]})
    press_apply(api, shown(api, made))
    kart.release.work.refresh_from_db()
    assert kart.release.work.summaries == {"de": "Autos."}
