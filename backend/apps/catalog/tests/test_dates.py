from collections.abc import Callable
from datetime import date

import pytest

from apps.catalog.models import Platform, Release, Work
from apps.catalog.models.dates import FAR_FUTURE, earliest, is_released, period, sort_date


@pytest.mark.parametrize(
    ("precision", "start", "expected"),
    [
        ("day", date(2026, 3, 5), (date(2026, 3, 5), date(2026, 3, 5))),
        ("week", date(2026, 3, 5), (date(2026, 3, 2), date(2026, 3, 8))),
        ("month", date(2026, 2, 17), (date(2026, 2, 1), date(2026, 2, 28))),
        ("quarter", date(2026, 8, 9), (date(2026, 7, 1), date(2026, 9, 30))),
        ("half", date(2026, 3, 1), (date(2026, 1, 1), date(2026, 6, 30))),
        ("half", date(2026, 9, 1), (date(2026, 7, 1), date(2026, 12, 31))),
        ("year", date(2026, 5, 5), (date(2026, 1, 1), date(2026, 12, 31))),
        ("tba", date(2026, 5, 5), (None, None)),
        ("day", None, (None, None)),
    ],
)
def test_period(precision: str, start: date | None, expected: tuple[date | None, ...]) -> None:
    assert period(precision, start) == expected


def test_sort_and_released() -> None:
    assert sort_date("tba", None) == FAR_FUTURE
    assert sort_date("quarter", date(2026, 8, 1)) == date(2026, 9, 30)
    assert is_released("quarter", date(2026, 8, 1), date(2026, 9, 30))
    assert not is_released("quarter", date(2026, 8, 1), date(2026, 9, 29))
    assert not is_released("tba", None, date(2100, 1, 1))


def test_release_normalizes_on_save(make_release: Callable[..., Release], switch: Platform) -> None:
    release = make_release("Future Game", switch)
    release.release_precision = "quarter"
    release.release_date = date(2099, 8, 15)
    release.save(update_fields=["release_precision"])
    release = Release.objects.get(pk=release.pk)
    assert release.release_date == date(2099, 7, 1)
    assert release.sort_date == date(2099, 9, 30)
    assert release.is_released is False
    release.release_precision = "tba"
    release.save()
    assert release.year is None


def test_earliest_is_out_first_and_most_exact() -> None:
    year, quarter = (date(2027, 1, 1), "year"), (date(2027, 1, 1), "quarter")
    assert earliest([year, quarter, (None, "tba")]) == quarter
    assert earliest([year, (date(2027, 12, 31), "day")]) == (date(2027, 12, 31), "day")
    assert earliest([(None, "tba"), (None, "day")]) == (None, "tba")
    assert earliest([]) == (None, "day")


def test_the_game_normalizes_on_save(db: None) -> None:
    work = Work.objects.create(
        title="Later", first_release_date=date(2027, 3, 31), first_release_precision="quarter"
    )
    assert work.first_release_date == date(2027, 1, 1)
    assert work.first_sort_date == date(2027, 3, 31)
    work.first_release_precision = "tba"
    work.save(update_fields=["first_release_precision"])
    work = Work.objects.get(pk=work.pk)
    assert (work.first_release_date, work.first_sort_date) == (None, FAR_FUTURE)
    assert Work(title="Unknown").first_release_precision == "day"
