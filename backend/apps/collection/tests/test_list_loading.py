"""A list is filtered and sorted over the whole library, so it loads per request only
what its fields read – and no field may read anything per item."""

import datetime
from collections.abc import Callable
from typing import Any

from django.db import connection
from django.test.utils import CaptureQueriesContext

from apps.catalog.models import Barcode, Company, Franchise, Platform, Release, Series, WorkFact
from apps.collection.models import Item, Library, Loan, Person, Tag
from apps.collection.selectors.conditions import NUMBERS, TEXT
from apps.collection.selectors.grouping import FIELDS
from apps.collection.selectors.items import RELATIONS
from apps.collection.selectors.sorting import SORT_KEYS


def furnish(item: Item, number: int) -> None:
    """Give the copy a row in every relation a field can read."""
    work = item.release.work
    work.series.add(Series.objects.get_or_create(name="Series")[0])
    work.franchises.add(Franchise.objects.get_or_create(name="Franchise")[0])
    work.developers.add(Company.objects.get_or_create(name="Studio")[0])
    item.release.developers.add(Company.objects.get_or_create(name="Port house")[0])
    WorkFact.objects.create(work=work, source="hltb", values={"main": 10 + number})
    Barcode.objects.create(release=item.release, code=f"40000000000{number:02d}")
    item.tags.add(Tag.objects.get_or_create(library=item.library, name="Tag")[0])
    borrower = Person.objects.get_or_create(library=item.library, name="Borrower")[0]
    Loan.objects.create(item=item, borrower=borrower, lent_on=datetime.date(2026, 1, number + 1))


def requests(library: Library) -> list[tuple[str, dict[str, Any]]]:
    """Every field in every role a list request can give it."""
    items, tree = f"/libraries/{library.pk}/items", f"/libraries/{library.pk}/tree"
    return [
        (items, {}),
        (tree, {}),
        *((items, {"sort": key}) for key in SORT_KEYS),
        *((items, {"section": key}) for key in FIELDS),
        *((tree, {"group_by": key}) for key in FIELDS),
        *((items, {"where": f"{key}?"}) for key in {*TEXT, *NUMBERS}),
    ]


def count(api: Any, path: str, params: dict[str, Any]) -> int:
    with CaptureQueriesContext(connection) as queries:
        response = api.get(path, params)
    assert response.status_code == 200, (params, response.json())
    return len(queries)


def test_no_field_reads_per_item(
    api: Any,
    library: Library,
    stocked: dict[str, Item],
    make_release: Callable[..., Release],
    switch: Platform,
) -> None:
    for number, item in enumerate(stocked.values()):
        furnish(item, number)
    before = [count(api, path, params) for path, params in requests(library)]
    for number in range(3, 9):
        release = make_release(f"Game {number}", switch, genres=("Racing",))
        furnish(Item.objects.create(library=library, release=release), number)
    after = [count(api, path, params) for path, params in requests(library)]
    slower = [
        (params, was, now)
        for (_path, params), was, now in zip(requests(library), before, after, strict=True)
        if now > was
    ]
    assert slower == []


def test_a_list_loads_only_what_it_reads(
    api: Any, library: Library, stocked: dict[str, Item]
) -> None:
    for number, item in enumerate(stocked.values()):
        furnish(item, number)
    path = f"/libraries/{library.pk}/tree"
    plain = count(api, path, {})
    assert count(api, path, {"group_by": "game.genres"}) == plain + 1
    assert count(api, path, {"group_by": "loan.to"}) == plain + 2  # loans and borrowers
    assert count(api, path, {"where": "game.time_main>=1"}) == plain + 1
    # The page that is sent carries everything, whatever the list was sorted by.
    sent = api.get(f"/libraries/{library.pk}/items", {"sort": "copy.added"}).json()["items"]
    assert {item["release"]["genres"][0]["name"] for item in sent} >= {"Racing", "Platformer"}
    assert all(item["tags"] for item in sent)


def test_every_relation_has_a_field() -> None:
    known = {*SORT_KEYS, *FIELDS, *TEXT, *NUMBERS}
    assert all(readers <= known for readers in RELATIONS.values())
