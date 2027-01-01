"""The wishlist, the one thing the tools change at once."""

import datetime
import json
from collections.abc import Callable
from decimal import Decimal
from typing import Any

import httpx
import pytest
from django.core.cache import cache

from apps.accounts.models import User
from apps.assistant.services import tools
from apps.assistant.services.tools import Context, ToolError
from apps.catalog.models import Platform, Release, ReviewStatus, Work
from apps.collection.models import Item, Library, LibraryMember, Role
from apps.providers.services.integrations import save
from apps.providers.tests.fakes import IGDB_GAME, response, router
from apps.tracking.models import WishlistEntry

Make = Callable[..., Release]


@pytest.fixture
def ctx(user: User, library: Library) -> Context:
    return Context(user, [library])


@pytest.fixture
def online(db: None, monkeypatch: pytest.MonkeyPatch) -> None:
    save("igdb", enabled=True, secrets={"client_id": "id", "client_secret": "secret"})
    cache.clear()
    answers: dict[str, Callable[..., httpx.Response]] = {
        "https://id.twitch.tv": lambda *a, **k: response(json={"access_token": "t"}),
        "https://api.igdb.com": lambda *a, **k: response(json=[IGDB_GAME]),
    }
    monkeypatch.setattr("httpx.post", router(answers))
    monkeypatch.setattr("httpx.get", router({}))


def add(ctx: Context, title: str, **wanted: Any) -> dict[str, Any]:
    return tools.call(ctx, "add_to_wishlist", {"title": title, **wanted})


def test_adds_a_game_of_the_catalog(
    ctx: Context, user: User, library: Library, make_release: Make, switch: Platform
) -> None:
    game = make_release("Pokémon Rubin", switch)
    Item.objects.create(library=library, release=game)
    made = add(
        ctx, "Pokémon Rubin", platform="switch", status="preordered",
        shop=" Corner Shop ", price=39.9, ordered_on="2026-12-01", note="for the trip",
    )  # fmt: skip
    entry = WishlistEntry.objects.get(user=user)
    assert (entry.release, entry.library, entry.status) == (game, None, "preordered")
    assert (entry.shop, entry.price) == ("Corner Shop", Decimal("39.90"))
    assert (entry.ordered_on, entry.notes) == (datetime.date(2026, 12, 1), "for the trip")
    assert made["added"] is True
    assert made["entry"]["entry_id"] == str(entry.pk)
    assert made["entry"]["in_collection"] is True
    # What was given isn't told again, as with everything private.
    assert not [word for word in ("Corner", "39.9", "trip") if word in json.dumps(made)]

    with pytest.raises(ToolError, match=str(entry.pk)):
        add(ctx, "Pokémon Rubin")
    with pytest.raises(ToolError, match="No platform is called"):
        add(ctx, "Pokémon Rubin", platform="Toaster")


def test_gives_options_instead_of_guessing(
    ctx: Context, make_release: Make, switch: Platform, nds: Platform
) -> None:
    here = make_release("Tetris", switch)
    make_release("Tetris", nds)
    make_release("Tetris Party", nds)
    asked = add(ctx, "Tetris")
    assert asked["added"] is False
    assert {(o["title"], o["platform"]) for o in asked["options"]} == {
        ("Tetris", switch.name), ("Tetris", nds.name),
    }  # fmt: skip
    # Only something alike: that is for the person to say, too.
    assert add(ctx, "Party")["added"] is False
    assert not WishlistEntry.objects.exists()

    [choice] = [o["choice"] for o in asked["options"] if o["platform"] == switch.name]
    assert add(ctx, "Tetris", choice=choice)["added"] is True
    assert WishlistEntry.objects.get().release == here
    for made_up in ("release:1", "release:" + str(ctx.user.pk), "igdb:1:2", "x", f"igdb::{nds.pk}"):
        with pytest.raises(ToolError, match="no such choice"):
            add(ctx, "Tetris", choice=made_up)


def test_takes_the_usual_release_of_a_game(
    ctx: Context, make_release: Make, switch: Platform
) -> None:
    usual = make_release("Celeste", switch)
    for region, edition in (("na", ""), ("pal", "Deluxe")):
        Release.objects.create(work=usual.work, platform=switch, region=region, edition=edition)
    assert add(ctx, "Celeste")["added"] is True
    assert add(ctx, "Celeste", region="na")["added"] is True
    regions = WishlistEntry.objects.values_list("release__region", "release__edition")
    assert set(regions) == {("pal", ""), ("na", "")}


def test_brings_in_a_game_the_catalog_lacks(ctx: Context, online: None, switch: Platform) -> None:
    made = add(ctx, "Super Mario Odyssey", platform="Switch")
    assert made["entry"]["title"] == "Super Mario Odyssey"
    release = WishlistEntry.objects.get().release
    assert (release.platform, release.region) == (switch, "pal")
    # The catalog has it now: found there, not brought in twice.
    with pytest.raises(ToolError, match="on the wishlist for"):
        add(ctx, "Super Mario Odyssey")
    assert Work.objects.count() == 1


def test_never_assumes_a_special_edition(
    ctx: Context, online: None, make_release: Make, switch: Platform
) -> None:
    special = make_release("Super Mario Odyssey", switch)
    Release.objects.filter(pk=special.pk).update(edition="Deluxe")
    # The catalog's game isn't known to be the source's: both are offered.
    asked = add(ctx, "Super Mario Odyssey")
    assert [o["edition"] for o in asked["options"]] == ["Deluxe", None]
    # Once it is, the usual release is meant.
    Work.objects.update(external_ids={"igdb": str(IGDB_GAME["id"])})
    assert add(ctx, "Super Mario Odyssey")["entry"]["edition"] is None
    assert Work.objects.count() == 1
    # Without a source there is only the special one, which is asked about.
    save("igdb", enabled=False)
    make_release("Celeste", switch)
    Release.objects.filter(work__title="Celeste").update(edition="Deluxe")
    assert add(ctx, "Celeste")["added"] is False


def test_enters_a_game_no_source_knows(
    ctx: Context, make_release: Make, switch: Platform, nds: Platform
) -> None:
    asked = add(ctx, "Skyward Tale", platform="Switch")
    assert (asked["added"], asked["options"]) == (False, [])
    assert "enter_by_hand" in asked["next"]
    assert not Work.objects.exists()

    with pytest.raises(ToolError, match="which platform"):
        add(ctx, "Skyward Tale", enter_by_hand=True)
    with pytest.raises(ToolError, match="not a date"):
        add(ctx, "Skyward Tale", platform="Switch", enter_by_hand=True, release_date="soon")
    with pytest.raises(ToolError, match="only for a game entered by hand"):
        add(ctx, "Skyward Tale", platform="Switch", release_date="2999")
    assert not Work.objects.exists()

    wanted = {"platform": "Switch", "enter_by_hand": True, "release_date": "2999-H1"}
    made = add(ctx, "Skyward Tale", **wanted)["entry"]
    assert (made["title"], made["platform"], made["region"]) == ("Skyward Tale", switch.name, "pal")
    assert (made["release_date"], made["release_date_precision"]) == ("2999-01-01", "half")
    # Once more: the same game, not another one.
    with pytest.raises(ToolError, match="on the wishlist for"):
        add(ctx, "skyward tale", **wanted)
    assert Release.objects.count() == 1

    # On another platform it is the same game only if that was chosen.
    elsewhere = add(ctx, "Skyward Tale", platform=nds.name)
    [option] = elsewhere["options"]
    assert option["platform"] == switch.name
    other = {"platform": nds.name, "enter_by_hand": True, "choice": option["choice"]}
    assert add(ctx, "Skyward Tale", **other)["entry"]["id"] == made["id"]
    assert Work.objects.count() == 1


def test_a_game_entered_by_hand_waits_for_review(
    other: User, user: User, library: Library, switch: Platform
) -> None:
    LibraryMember.objects.create(library=library, user=other, role=Role.EDITOR)
    ctx = Context(other, [library])
    add(ctx, "Skyward Tale", platform="Switch", enter_by_hand=True, release_date="tba")
    release = Release.objects.get()
    assert (release.created_by, release.review_status) == (other, ReviewStatus.PENDING)
    assert release.release_precision == "tba"


def test_finds_a_renamed_game_by_its_other_name(
    ctx: Context, online: None, monkeypatch: pytest.MonkeyPatch, switch: Platform
) -> None:
    monkeypatch.setitem(IGDB_GAME, "alternative_names", [{"name": "Cappy's Journey"}])
    assert add(ctx, "Cappys Journey")["entry"]["title"] == "Super Mario Odyssey"
    asked = add(ctx, "Something else")
    assert [o["also_called"] for o in asked["options"]] == [["Cappy's Journey"]]


def test_odd_values(ctx: Context, make_release: Make, switch: Platform) -> None:
    make_release("Celeste", switch)
    for wrong in ({"title": "   "}, {"title": "Celeste", "price": 999_999.999}):
        with pytest.raises(ToolError):
            tools.call(ctx, "add_to_wishlist", wrong)
    made = add(ctx, " Celeste ", platform=" ", shop="Corner Shop", price=999_999)
    entry = made["entry"]["entry_id"]
    with pytest.raises(ToolError, match="Nothing to change"):
        tools.call(ctx, "update_wishlist", {"entry_id": entry, "shop": "  ", "add_note": " "})
    assert WishlistEntry.objects.get().shop == "Corner Shop"
    assert tools.call(ctx, "list_upcoming", {})["total"] == 1


def test_only_who_may_add_games_brings_one_in(
    other: User, library: Library, online: None, make_release: Make, switch: Platform
) -> None:
    ctx = Context(other, [])
    with pytest.raises(ToolError, match="may not add"):
        add(ctx, "Super Mario Odyssey")
    with pytest.raises(ToolError, match="may not add"):
        add(ctx, "Super Mario Odyssey", platform="Switch", enter_by_hand=True)
    with pytest.raises(ToolError, match="may not add"):
        add(ctx, "Super Mario Odyssey", choice=f"igdb:26758:{switch.pk}")
    assert not Work.objects.exists()
    # What is in the catalog can be wished for by everybody.
    make_release("Celeste", switch)
    assert add(ctx, "Celeste")["added"] is True


def test_a_source_that_does_not_answer(
    ctx: Context, online: None, monkeypatch: pytest.MonkeyPatch, switch: Platform
) -> None:
    monkeypatch.setattr("httpx.post", router({}))
    cache.clear()
    with pytest.raises(ToolError, match="did not answer"):
        add(ctx, "Super Mario Odyssey")
    with pytest.raises(ToolError, match="Quelle antwortet"):
        add(ctx, "Super Mario Odyssey", choice=f"igdb:26758:{switch.pk}")


def test_updates_an_entry(
    ctx: Context, user: User, other: User, make_release: Make, switch: Platform
) -> None:
    game = make_release("Celeste", switch)
    entry = WishlistEntry.objects.create(user=user, release=game, notes="blue box", shop="Old")
    theirs = WishlistEntry.objects.create(user=other, release=game)

    def update(pk: Any = entry.pk, **change: Any) -> dict[str, Any]:
        return tools.call(ctx, "update_wishlist", {"entry_id": str(pk), **change})

    done = update(status="bought", price=20, ordered_on="2026-12-24", add_note="paid by card")
    assert done["changed"] == ["notes", "ordered_on", "price", "status"]
    assert done["entry"]["status"] == "bought"
    assert not [word for word in ("blue", "card", "20.0", "Old") if word in json.dumps(done)]
    entry.refresh_from_db()
    assert (entry.price, entry.shop) == (Decimal("20.00"), "Old")
    assert entry.notes == "blue box\npaid by card"

    update(clear=["price", "ordered_on", "shop"])
    entry.refresh_from_db()
    assert (entry.price, entry.ordered_on, entry.shop) == (None, None, "")
    assert entry.status == "bought"

    for change in ({}, {"price": 5, "clear": ["price"]}, {"release_date": "2027-01-01"}):
        with pytest.raises(ToolError):
            update(**change)
    with pytest.raises(ToolError, match="no such entry"):
        update(theirs.pk, status="bought")


def test_a_narrowed_access_keeps_to_its_libraries(
    user: User, library: Library, make_release: Make, switch: Platform
) -> None:
    retro = Library.objects.create(name="Retro", owner=user)
    entry = WishlistEntry.objects.create(
        user=user, release=make_release("Hidden", switch), library=retro
    )
    narrow = Context(user, [library], narrowed=True)
    with pytest.raises(ToolError, match="no such entry"):
        tools.call(narrow, "update_wishlist", {"entry_id": str(entry.pk), "status": "bought"})
    with pytest.raises(ToolError) as told:
        add(narrow, "Hidden")
    assert str(entry.pk) not in str(told.value)


def test_one_entry_for_several_platforms(
    ctx: Context, make_release: Make, switch: Platform, nds: Platform
) -> None:
    first = make_release("Celeste", switch)
    Release.objects.create(work=first.work, platform=nds, region="pal")
    add(ctx, "Celeste", platform=switch.name)
    entry = add(ctx, "Celeste", platform=nds.name)["entry"]
    assert entry["platforms"] == [switch.name, nds.name]
    assert tools.call(ctx, "list_upcoming", {})["total"] == 1

    def change(**fields: Any) -> dict[str, Any]:
        return tools.call(ctx, "update_wishlist", {"entry_id": entry["entry_id"], **fields})

    # Bought is one of them: which one has to be said.
    with pytest.raises(ToolError, match="For which platform"):
        change(status="bought")
    bought = change(status="bought", platform=nds.name)["entry"]
    assert (bought["platforms"], bought["status"]) == ([nds.name], "bought")
    assert tools.call(ctx, "list_upcoming", {})["total"] == 2
    with pytest.raises(ToolError, match="doesn't name one"):
        change(status="bought", platform=nds.name)
