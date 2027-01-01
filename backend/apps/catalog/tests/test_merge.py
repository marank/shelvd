# ruff: noqa: E501  (title tables read better unwrapped)
import io
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from PIL import Image

from apps.catalog.models import Genre, Platform, Release, Work
from apps.catalog.services.editions import split_edition
from apps.catalog.services.merge import merge_works, move_release
from apps.catalog.services.releases import remove_work_cover, set_work_cover
from apps.catalog.signals import work_merged
from apps.collection.models import Item, Library


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("Dave The Diver: Complete Edition", ("Dave The Diver", "Complete Edition")),
        ("The Witcher 3 - Wild Hunt Complete Edition", ("The Witcher 3 - Wild Hunt", "Complete Edition")),
        ("Stardew Valley - Collector's Edition", ("Stardew Valley", "Collector's Edition")),
        ("Rayman: 30th Anniversary Edition", ("Rayman", "30th Anniversary Edition")),
        ("Kirby (Nintendo Switch 2 Edition)", ("Kirby", "Nintendo Switch 2 Edition")),
        ("Death Stranding Director's Cut", ("Death Stranding", "Director's Cut")),
        ("Deluxe Edition", ("Deluxe Edition", "")),
        ("Zelda", ("Zelda", "")),
    ],
)  # fmt: skip
def test_split_edition(title: str, expected: tuple[str, str]) -> None:
    assert split_edition(title) == expected


def test_move_and_merge(
    api: Any,
    library: Library,
    make_release: Callable[..., Release],
    switch: Platform,
    nds: Platform,
) -> None:
    base = make_release("Dave the Diver", switch, genres=("Adventure",))
    complete = make_release("Dave The Diver: Complete Edition", switch)
    complete.work.summaries = {"en": "Diving and sushi."}
    complete.work.save()
    picture = io.BytesIO()
    Image.new("RGB", (3, 4)).save(picture, "PNG")
    upload = SimpleUploadedFile("cover.png", picture.getvalue())
    set_work_cover(complete.work, upload, max_mb=1, source="igdb")
    Item.objects.create(library=library, release=complete)

    merged = api.post(f"/catalog/works/{complete.work_id}/merge", {"target_id": str(base.work_id)})
    assert merged.status_code == 200, merged.json()
    body = merged.json()
    assert body["title"] == "Dave the Diver"
    assert body["summary"] == "Diving and sushi."  # filled from the merged game
    assert len(body["releases"]) == 2
    complete.refresh_from_db()
    assert (complete.work_id, complete.edition, complete.title) == (
        base.work_id,
        "Complete Edition",
        "",
    )
    assert Item.objects.get().release == complete  # copies came along
    base.work.refresh_from_db()
    assert (base.work.cover_width, base.work.cover_source) == (3, "igdb")
    assert not Work.objects.filter(title__startswith="Dave The Diver:").exists()
    assert (
        api.post(
            f"/catalog/works/{base.work_id}/merge", {"target_id": str(base.work_id)}
        ).status_code
        == 400
    )

    # Split it out again: the release becomes a game of its own.
    own = api.post(
        f"/catalog/releases/{complete.pk}/move", {"title": "Dave the Diver Complete"}
    ).json()
    assert own["work_title"] == "Dave the Diver Complete"
    assert own["work_id"] != str(base.work_id)
    new_work = Work.objects.get(pk=own["work_id"])
    assert [g.name for g in new_work.genres.all()] == ["Adventure"]
    # And back: moving the only release away deletes the then empty game.
    back = api.post(f"/catalog/releases/{complete.pk}/move", {"work_id": str(base.work_id)}).json()
    assert back["work_id"] == str(base.work_id)
    assert not Work.objects.filter(pk=new_work.pk).exists()
    assert (
        api.post(
            f"/catalog/releases/{complete.pk}/move", {"work_id": str(base.work_id)}
        ).status_code
        == 400
    )

    # A release with a different regional title keeps it.
    jp = make_release("Pocket Monsters", nds)
    moved = api.post(f"/catalog/releases/{jp.pk}/move", {"work_id": str(base.work_id)}).json()
    assert moved["title"] == "Pocket Monsters"
    assert api.post(f"/catalog/releases/{jp.pk}/move", {}).json()["work_title"] == "Pocket Monsters"


def test_work_search(api: Any, make_release: Callable[..., Release], switch: Platform) -> None:
    one = make_release("Hyrule Warriors", switch)
    make_release("Hyrule Warriors: Age of Calamity", switch)
    found = api.get("/catalog/works", {"q": "hyrule warriors"}).json()
    assert [w["title"] for w in found] == ["Hyrule Warriors", "Hyrule Warriors: Age of Calamity"]
    assert found[0]["platforms"] == ["Switch"]
    assert found[0]["releases"] == 1
    assert found[0]["cover_url"] is None
    excluded = api.get("/catalog/works", {"q": "hyrule", "exclude": str(one.work_id)}).json()
    assert [w["title"] for w in excluded] == ["Hyrule Warriors: Age of Calamity"]


def test_split_editions_command(make_release: Callable[..., Release], switch: Platform) -> None:
    make_release("Cyberpunk 2077", switch)
    ultimate = make_release("Cyberpunk 2077: Ultimate Edition", switch)
    witcher = make_release("The Witcher 3 - Wild Hunt Complete Edition", switch)
    Genre.objects.create(name="RPG")
    out = io.StringIO()
    call_command("split_editions", "--dry-run", stdout=out)
    assert "1 merged, 1 renamed," in out.getvalue()
    assert Work.objects.count() == 3
    call_command("split_editions", stdout=io.StringIO())
    ultimate.refresh_from_db()
    witcher.refresh_from_db()
    assert ultimate.work.title == "Cyberpunk 2077"
    assert ultimate.edition == "Ultimate Edition"
    assert (witcher.work.title, witcher.edition) == (
        "The Witcher 3 - Wild Hunt",
        "Complete Edition",
    )
    assert witcher.title == ""
    assert Work.objects.count() == 2


def test_move_keeps_the_cover_of_a_game_that_stays(
    make_release: Callable[..., Release], switch: Platform, nds: Platform
) -> None:
    """A game keeping other releases keeps its cover file to itself: removing the target's
    cover later must not delete it."""
    moved = make_release("Pokémon Black", switch)
    Release.objects.create(work=moved.work, platform=nds, region="na")
    source = moved.work
    source.cover.save("key.png", ContentFile(b"png"), save=True)
    target = make_release("Pokemon Black", nds).work

    move_release(moved, target)
    remove_work_cover(target)
    source.refresh_from_db()
    assert Path(source.cover.path).exists()


@pytest.mark.django_db
def test_merge_tells_others_to_move_their_rows() -> None:
    """Add-ons keep rows pointing at games; they move with the merge (catalog.signals)."""
    seen: list[tuple[str, str]] = []

    def receiver(sender: object, source: Work, target: Work, **kwargs: object) -> None:
        seen.append((source.title, target.title))

    work_merged.connect(receiver)
    try:
        source = Work.objects.create(title="Old")
        target = Work.objects.create(title="New")
        merge_works(source, target)
    finally:
        work_merged.disconnect(receiver)
    assert seen == [("Old", "New")]


def test_a_first_release_keeps_its_precision(
    api: Any, make_release: Callable[..., Release], switch: Platform, nds: Platform
) -> None:
    known, empty = make_release("Known", switch), make_release("Empty", switch)
    Work.objects.filter(pk=known.work_id).update(
        first_release_date="2027-01-01", first_release_precision="year"
    )

    def first(work_id: Any) -> tuple[str, str]:
        body = api.get(f"/catalog/works/{work_id}").json()
        return body["first_release_date"], body["first_release_precision"]

    copy = api.post(f"/catalog/works/{known.work_id}/duplicate", {}).json()["id"]
    assert first(copy) == ("2027-01-01", "year")
    # A release that becomes a game of its own brings its date, else the game's.
    dated = Release.objects.create(
        work=known.work, platform=nds, release_date=date(2027, 4, 1), release_precision="quarter"
    )
    bare = Release.objects.create(work=known.work, platform=nds, region="na")
    for release, expected in ((dated, ("2027-04-01", "quarter")), (bare, ("2027-01-01", "year"))):
        release.refresh_from_db()
        assert first(move_release(release, None, "Own").pk) == expected
    api.post(f"/catalog/works/{known.work_id}/merge", {"target_id": str(empty.work_id)})
    assert first(empty.work_id) == ("2027-01-01", "year")
