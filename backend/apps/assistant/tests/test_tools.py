"""The tools themselves, called as a model would, without a protocol around them."""

import datetime
import json
from collections.abc import Callable
from typing import Any

import pytest

from apps.accounts.models import User
from apps.assistant.services import tokens, tools
from apps.assistant.services.tools import Context, ToolError
from apps.catalog.models import Franchise, Platform, Release, Series, Work, WorkFact
from apps.collection.models import Item, Library, Loan, Location, Person
from apps.collection.selectors.items import list_items
from apps.play.models import PlayState, WorkRating
from apps.providers.services import integrations
from apps.sharing.models import CustomList, ListEntry
from apps.tracking.models import WishlistEntry

Make = Callable[..., Release]


@pytest.fixture
def ctx(user: User, library: Library) -> Context:
    return Context(user, [library])


def titles(result: dict[str, Any]) -> list[str]:
    """Of a search's games, another tool's entries, or a checked title's matches."""
    listed = next(result[key] for key in ("games", "entries", "matches") if key in result)
    return [game["title"] for game in listed]


def test_search_by_how_a_game_is_played(
    ctx: Context, library: Library, make_release: Make, switch: Platform
) -> None:
    party = make_release("Party", switch, developers=("Nintendo EPD",), publisher="Nintendo")
    alone = make_release("Alone", switch, developers=("Team Cherry",), publisher="Small Box Games")
    plain = make_release("Plain", switch)
    for release in (party, alone, plain):
        Item.objects.create(library=library, release=release)
    Release.objects.filter(pk=party.pk).update(players_offline=4, players_online=8)
    Release.objects.filter(pk=alone.pk).update(players_offline=1)
    Work.objects.filter(pk=party.work_id).update(
        perspectives=["third_person"], languages={"de": ["audio"], "en": ["audio"]}
    )
    Work.objects.filter(pk=alone.work_id).update(
        perspectives=["side_view"], languages={"en": ["interface"]}
    )

    def found(**wanted: Any) -> list[str]:
        return titles(tools.call(ctx, "search_games", wanted))

    assert found(min_players_offline=2) == ["Party"]
    assert found(min_players_online=2) == ["Party"]
    assert found(perspectives=["side"]) == ["Alone"]
    assert found(developers=["cherry"]) == ["Alone"]
    # The company on the box, which the result names too.
    assert found(publishers=["small box"]) == ["Alone"]
    [game] = tools.call(ctx, "search_games", {"publishers": ["nintendo"]})["games"]
    assert game["publishers"] == ["Nintendo"]
    listed = tools.call(ctx, "list_values", {"field": "publishers"})["values"]
    assert listed == [{"name": "Nintendo", "count": 1}, {"name": "Small Box Games", "count": 1}]
    assert found(languages=["german"]) == ["Party"]
    assert found(limit=1, offset=1) == ["Party"]
    assert sorted(found(sort="random")) == ["Alone", "Party", "Plain"]


def test_search_by_the_copy_on_the_shelf(
    ctx: Context, library: Library, make_release: Make, switch: Platform
) -> None:
    imported = make_release("Imported", switch)
    Release.objects.filter(pk=imported.pk).update(region="jp", edition="Collector's Edition")
    plain = make_release("Plain", switch)
    Release.objects.filter(pk=plain.pk).update(age_rating="USK 6")
    loose = Item.objects.create(
        library=library, release=imported, completeness="loose", condition="good"
    )
    Item.objects.create(library=library, release=plain, format="digital")
    # A second, sealed copy of the plain game – and a sold one from Japan.
    sealed = Release.objects.create(work=plain.work, platform=switch, region="na")
    Item.objects.create(library=library, release=sealed, completeness="sealed")
    Item.objects.create(library=library, release=imported, status="sold", condition="poor")
    Item.objects.filter(pk=loose.pk).update(created_at="2024-03-05T12:00:00Z")

    def found(**wanted: Any) -> list[str]:
        return titles(tools.call(ctx, "search_games", wanted))

    assert found(regions=["jp"]) == ["Imported"]
    assert found(editions=["collector"]) == ["Imported"]
    assert found(formats=["digital"]) == ["Plain"]
    assert found(completeness=["sealed", "loose"]) == ["Imported", "Plain"]
    assert found(age_ratings=["usk 6"]) == ["Plain"]
    assert found(added_until="2024-12-31") == ["Imported"]
    assert found(added_from="2025-01-01") == ["Plain"]
    # One copy must be all of it: the sealed one isn't the digital one.
    assert found(formats=["digital"], completeness=["sealed"]) == []
    # A sold copy counts only when asked for.
    assert found(conditions=["poor"]) == []
    assert found(conditions=["poor"], include_sold=True) == ["Imported"]
    # The copies that fit come along.
    [game] = tools.call(ctx, "search_games", {"completeness": ["sealed"]})["games"]
    assert [(c["region"], c["completeness"]) for c in game["matching_copies"]] == [("na", "sealed")]
    assert "matching_copies" not in tools.call(ctx, "search_games", {})["games"][0]


def test_a_query_finds_nothing_out_about_people_places_and_notes(
    ctx: Context, library: Library, stocked: dict[str, Item], user: User
) -> None:
    item = stocked["zelda"]
    item.notes = "birthday present"
    item.owner = Person.objects.create(library=library, name="Annegret")
    item.location = Location.objects.create(library=library, name="Cellar")
    item.save()
    friend = Person.objects.create(library=library, name="Balthasar")
    Loan.objects.create(item=item, borrower=friend, lent_on=datetime.date(2026, 1, 1))
    for word in ("birthday", "Annegret", "Cellar", "Balthasar"):
        assert len(list_items(library, query=word)) == 1  # the person's own search does
        assert tools.call(ctx, "search_games", {"query": word})["total"] == 0
    assert tools.call(ctx, "search_games", {"query": "zelda"})["total"] == 1


def test_similar_games_say_what_they_share(
    ctx: Context, user: User, library: Library, make_release: Make, switch: Platform
) -> None:
    dread = make_release("Metroid Dread", switch, genres=("Platform", "Adventure"))
    prime = make_release("Metroid Prime", switch, genres=("Shooter",))
    hollow = make_release("Hollow Knight", switch, genres=("Platform", "Adventure"))
    ori = make_release("Ori", switch, genres=("Platform", "Adventure"))
    tetris = make_release("Tetris", switch, genres=("Puzzle",))
    sold = make_release("Sold", switch, genres=("Platform",))
    for release in (dread, prime, hollow, ori, tetris):
        Item.objects.create(library=library, release=release)
    Item.objects.create(library=library, release=sold, status="sold")
    metroid = Series.objects.create(name="Metroid")
    metroid.works.add(dread.work, prime.work)
    Work.objects.filter(pk__in=[dread.work_id, tetris.work_id]).update(perspectives=["side_view"])
    WorkFact.objects.create(work=ori.work, source="opencritic", values={"score": 90})
    PlayState.objects.create(user=user, work=ori.work, platform=switch, status="finished")

    like = {"similar_to": str(dread.work_id)}
    result = tools.call(ctx, "search_games", like)
    # The series counts most, equals go by score; a shared perspective alone is nothing.
    assert titles(result) == ["Metroid Prime", "Ori", "Hollow Knight"]
    assert result["games"][0]["shared"] == {"series": ["Metroid"]}
    assert result["games"][1]["shared"] == {"genres": ["Adventure", "Platform"]}
    assert result["similar_to"] == "Metroid Dread"
    unplayed = tools.call(ctx, "search_games", {**like, "play_status": ["unplayed"], "limit": 1})
    assert (titles(unplayed), unplayed["total"]) == (["Metroid Prime"], 2)
    # Like it and of a kind: every filter of the search applies, and its sorts.
    assert titles(tools.call(ctx, "search_games", {**like, "genres": ["Adventure"]})) == [
        "Ori",
        "Hollow Knight",
    ]
    by_score = tools.call(ctx, "search_games", {**like, "sort": "best_rated"})
    assert titles(by_score)[0] == "Ori"
    assert titles(tools.call(ctx, "search_games", {**like, "offset": 2})) == ["Hollow Knight"]
    with pytest.raises(ToolError):
        tools.call(ctx, "search_games", {"similar_to": "00000000-0000-0000-0000-000000000000"})


def test_a_series_with_its_gaps(
    ctx: Context, user: User, library: Library, make_release: Make, switch: Platform, nds: Platform
) -> None:
    first = make_release("Metroid", nds, year=1986)
    dread = make_release("Metroid Dread", switch, year=2021)
    sold = make_release("Metroid Prime", switch, year=2002)
    figure = make_release("Samus", switch)
    Work.objects.filter(pk=figure.work_id).update(media_type="toy")
    series = Series.objects.create(name="Metroid")
    series.works.add(first.work, dread.work, figure.work)
    Franchise.objects.create(name="Metroid").works.add(sold.work, dread.work)
    Series.objects.create(name="Mario Kart")
    Series.objects.create(name="Mario Party")
    Item.objects.create(library=library, release=dread)
    Item.objects.create(library=library, release=sold, status="sold")
    PlayState.objects.create(user=user, work=first.work, platform=nds, status="finished")
    WorkRating.objects.create(user=user, work=first.work, rating=8)

    result = tools.call(ctx, "series_overview", {"name": " metroid "})
    assert (result["total"], result["owned"]) == (3, 1)
    assert [(g["title"], g["in_collection"], g["owned_on"]) for g in result["entries"]] == [
        ("Metroid", False, []),
        ("Metroid Prime", False, []),
        ("Metroid Dread", True, [switch.name]),
    ]
    first = result["entries"][0]
    assert (first["first_released"], first["first_released_precision"]) == ("1986-01-01", "day")
    assert (first["play_status"], first["my_rating"]) == ("finished", 8)
    assert first["known_platforms"] == [nds.name]
    # A part of the name will do where only one fits.
    assert tools.call(ctx, "series_overview", {"name": "Kart"})["series"] == ["Mario Kart"]
    with pytest.raises(ToolError, match='"Mario Kart", "Mario Party"'):
        tools.call(ctx, "series_overview", {"name": "mario"})
    with pytest.raises(ToolError, match="No series"):
        tools.call(ctx, "series_overview", {"name": "Halo"})


def test_the_collection_in_figures(
    ctx: Context, user: User, library: Library, stocked: dict[str, Item], nds: Platform
) -> None:
    zelda, sonic = stocked["zelda"].release, stocked["sonic"].release
    port = Release.objects.create(work=zelda.work, platform=nds, region="pal")
    Item.objects.create(library=library, release=port, status="sold")
    WorkFact.objects.create(work=zelda.work, source="hltb", values={"main": 50})
    WorkFact.objects.create(work=sonic.work, source="hltb", values={"main": 6})
    PlayState.objects.create(user=user, work=sonic.work, platform=nds, status="finished")
    WorkRating.objects.create(user=user, work=sonic.work, rating=7)

    stats = tools.call(ctx, "collection_stats", {})
    assert (stats["titles"], stats["copies"]) == (3, 3)
    assert stats["by_play_status"]["unplayed"] == 2
    assert stats["by_play_status"]["finished"] == 1
    # The port was sold: Zelda isn't owned there any more.
    assert {p["name"]: p["count"] for p in stats["by_platform"]}[nds.name] == 1
    assert stats["my_ratings"] == {"rated": 1, "average": 7.0}
    assert stats["unplayed_hours_main_story"] == {
        "hours": 50.0,
        "with_known_length": 1,
        "without": 1,
    }
    empty = Library.objects.create(name="Empty", owner=user)
    assert tools.call(Context(user, [empty]), "collection_stats", {})["my_ratings"] == {
        "rated": 0,
        "average": None,
    }


def test_what_is_the_persons_alone(
    user: User, other: User, library: Library, make_release: Make, switch: Platform, nds: Platform
) -> None:
    day = datetime.date
    soon = make_release("Soon", switch)
    soon.release_date, soon.release_precision = day(2999, 7, 1), "quarter"
    soon.save()
    out_now = make_release("Out", switch)
    out_now.release_date, out_now.release_precision = day(2020, 1, 1), "day"
    out_now.save()
    owned = make_release("Owned", switch)
    Item.objects.create(library=library, release=owned)
    retro = Library.objects.create(name="Retro", owner=user)
    hidden = Item.objects.create(library=retro, release=make_release("Hidden", nds))
    WishlistEntry.objects.create(
        user=user, release=soon, status="preordered", price="69.99", shop="Shop X", notes="secret"
    )
    WishlistEntry.objects.create(user=user, release=out_now, library=retro)
    WishlistEntry.objects.create(user=other, release=owned)
    for release, status, finished in (
        (owned, "finished", day(2026, 3, 1)),
        (hidden.release, "finished", day(2026, 5, 1)),
        (soon, "started", None),
        (out_now, "unplayed", None),
    ):
        PlayState.objects.create(
            user=user, work=release.work, platform=release.platform, status=status,
            finished_on=finished,
        )  # fmt: skip
    WorkRating.objects.create(user=user, work=owned.work, rating=9)
    top = CustomList.objects.create(owner=user, name="Top 10", descriptions={"de": "secret"})
    for position, release, item in ((2, owned, None), (1, hidden.release, hidden), (3, soon, None)):
        ListEntry.objects.create(
            custom_list=top, release=release, item=item, position=position, note="secret"
        )
    CustomList.objects.create(owner=other, name="Bob's")

    wide = Context(user, [library, retro])
    upcoming = tools.call(wide, "list_upcoming", {})
    assert titles(upcoming) == ["Out", "Soon"]
    assert upcoming["entries"][1] == {
        "entry_id": str(WishlistEntry.objects.get(release=soon).pk),
        "region": soon.region,
        "id": str(soon.work_id),
        "title": "Soon",
        "platform": switch.name,
        "platforms": [switch.name],
        "edition": None,
        "release_date": "2999-07-01",
        "release_date_precision": "quarter",
        "is_released": False,
        "status": "preordered",
        "in_collection": False,
    }
    assert titles(tools.call(wide, "list_upcoming", {"include_released": False})) == ["Soon"]

    history = tools.call(wide, "play_history", {})
    assert titles(history) == ["Hidden", "Owned", "Soon"]
    assert (history["total"], history["entries"][1]["my_rating"]) == (3, 9)
    assert history["entries"][2]["in_collection"] is False
    spring = {"finished_from": "2026-01-01", "finished_until": "2026-04-30"}
    assert titles(tools.call(wide, "play_history", spring)) == ["Owned"]
    started = tools.call(wide, "play_history", {"play_status": ["started"]})
    assert titles(started) == ["Soon"]

    assert tools.call(wide, "my_lists", {}) == {"lists": [{"name": "Top 10", "count": 3}]}
    read = tools.call(wide, "my_lists", {"name": "top 10"})
    assert titles(read) == ["Hidden", "Owned", "Soon"]
    with pytest.raises(ToolError, match='"Top 10"'):
        tools.call(wide, "my_lists", {"name": "Bob's"})
    said = json.dumps([upcoming, history, read])
    assert not [word for word in ("secret", "69.99", "Shop X") if word in said]

    # Narrowed to one library, nothing tied to the other shows.
    narrow = Context(user, [library], narrowed=True)
    assert titles(tools.call(narrow, "list_upcoming", {})) == ["Soon"]
    assert titles(tools.call(narrow, "play_history", {})) == ["Owned"]
    assert tools.call(narrow, "my_lists", {})["lists"][0]["count"] == 2
    assert titles(tools.call(narrow, "my_lists", {"name": "Top 10"})) == ["Owned", "Soon"]


def test_a_token_for_some_libraries_is_narrowed(user: User, library: Library, client: Any) -> None:
    integrations.save("mcp", enabled=True)
    retro = Library.objects.create(name="Retro", owner=user)
    release = Release.objects.create(
        work=Work.objects.create(title="Hidden"), platform=Platform.objects.get(slug="nds")
    )
    WishlistEntry.objects.create(user=user, release=release, library=retro)

    def upcoming(library_ids: list[Any]) -> int:
        secret = tokens.create_token(user, "Test", library_ids)[1]
        params = {"name": "list_upcoming", "arguments": {}}
        body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": params}
        reply = client.post(
            "/api/mcp", body, content_type="application/json",
            headers={"Authorization": f"Bearer {secret}"},
        )  # fmt: skip
        total: int = reply.json()["result"]["structuredContent"]["total"]
        return total

    assert upcoming([]) == 1
    assert upcoming([library.pk]) == 0


def test_a_list_of_titles_against_the_collection(
    ctx: Context, library: Library, make_release: Make, switch: Platform, nds: Platform
) -> None:
    postal = make_release("POSTAL: Brain Damaged", switch, publisher="Super Rare Games")
    grime = make_release("GRIME", switch)
    plus = make_release("N++", switch)
    echoes = make_release("Chained Echoes", switch)
    pokemon = make_release("Pokémon Pearl", nds)
    sold = make_release("Sable", switch)
    Item.objects.create(library=library, release=postal, title="Postal 4½")
    for release in (grime, pokemon, plus, echoes):
        Item.objects.create(library=library, release=release)
    Item.objects.create(library=library, release=grime)
    Item.objects.create(library=library, release=sold, status="sold")

    asked = ["Postal - Brain Damaged", "GRIME Definitive Edition", "pokemon pearl", "Sable", "?"]
    result = tools.call(ctx, "check_titles", {"titles": [*asked, "The Grime", "postal 4½"]})
    assert (result["asked"], result["in_collection"]) == (7, 4)
    more = tools.call(
        ctx,
        "check_titles",
        {"titles": ["N++ Ultimate Edition", "n ++", "Chained Echoes (Complete Edition)", "N"]},
    )
    # "+" counts as a word; what stands in brackets may be left out.
    assert [row["in_collection"] for row in more["titles"]] == [False, True, True, False]
    assert titles({"games": more["titles"][0]["similar"]}) == ["N++"]
    rows = {row["asked"]: row for row in result["titles"]}
    # Case, punctuation, accents and a leading article don't matter; two copies are one game.
    assert rows["Postal - Brain Damaged"]["matches"] == [
        {
            "id": str(postal.work_id),
            "title": "POSTAL: Brain Damaged",
            "platforms": [switch.name],
            "play_status": "unplayed",
            "copies": [{"platform": switch.name, "publisher": "Super Rare Games", "edition": None}],
        }
    ]
    # Two copies are one game, each named with what it is.
    assert [len(game["copies"]) for game in rows["The Grime"]["matches"]] == [2]
    assert titles(rows["pokemon pearl"]) == ["Pokémon Pearl"]
    assert titles(rows["The Grime"]) == ["GRIME"]
    # The title a copy carries here finds its game too.
    assert titles(rows["postal 4½"]) == ["POSTAL: Brain Damaged"]
    # An edition or subtitle is offered, not counted; a sold copy isn't owned.
    assert rows["GRIME Definitive Edition"]["in_collection"] is False
    assert titles({"games": rows["GRIME Definitive Edition"]["similar"]}) == ["GRIME"]
    assert rows["Sable"] == {"asked": "Sable", "in_collection": False}
    assert rows["?"] == {"asked": "?", "in_collection": False}

    on_nds = tools.call(
        ctx, "check_titles", {"titles": ["GRIME", "Pokemon Pearl"], "platforms": ["DS"]}
    )
    assert [row["in_collection"] for row in on_nds["titles"]] == [False, True]
    # One publisher's list: the same game from somebody else doesn't count.
    rare = {"titles": ["GRIME", "Postal: Brain Damaged"], "publishers": ["super rare"]}
    assert [row["in_collection"] for row in tools.call(ctx, "check_titles", rare)["titles"]] == [
        False,
        True,
    ]
    with pytest.raises(ToolError):
        tools.call(ctx, "check_titles", {"titles": []})
