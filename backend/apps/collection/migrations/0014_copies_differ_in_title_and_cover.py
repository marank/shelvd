"""A copy differs from its release in title and cover only. One that said more – another
edition, region or date – is a copy of another release: it moves to the release of its
game and platform with exactly those values, or to a new, unreviewed one."""

import calendar
from datetime import date, timedelta

from django.core.files.base import ContentFile
from django.db import migrations

COPIED = ("title", "age_rating", "players_offline", "players_online", "publisher_id")

# The catalog's period rules as they were when this migration was written
# (catalog/models/dates.py), kept here so that later changes there don't change it.
FAR_FUTURE = date(2999, 12, 31)


def period(precision, start, end=None):
    """The period's first and last day."""
    if precision == "tba" or start is None:
        return None, None
    if precision == "day":
        return start, start
    if precision == "week":
        monday = start - timedelta(days=start.weekday())
        return monday, monday + timedelta(days=6)
    if precision == "month":
        last = calendar.monthrange(start.year, start.month)[1]
        return start.replace(day=1), start.replace(day=last)
    if precision == "quarter":
        first_month = (start.month - 1) // 3 * 3 + 1
        last = calendar.monthrange(start.year, first_month + 2)[1]
        return date(start.year, first_month, 1), date(start.year, first_month + 2, last)
    if precision == "half":
        if start.month <= 6:
            return date(start.year, 1, 1), date(start.year, 6, 30)
        return date(start.year, 7, 1), date(start.year, 12, 31)
    if precision == "year":
        return date(start.year, 1, 1), date(start.year, 12, 31)
    return start, max(end or start, start)  # a window


def sort_date(precision, start, end):
    """The day a release is surely out: the end of its period (unknown: far future)."""
    return period(precision, start, end)[1] or FAR_FUTURE


def _wanted(item):
    """Region, edition and date as the copy showed them."""
    source = item.release
    if item.release_precision_override:
        precision = item.release_precision_override
        start, end = period(precision, item.release_date_override, item.release_date_end_override)
        end = end if precision == "window" else None
    else:
        precision = source.release_precision
        start, end = source.release_date, source.release_date_end
    return {
        "region": item.region_override or source.region,
        "edition": item.edition_override or source.edition,
        "release_precision": precision,
        "release_date": start,
        "release_date_end": end,
    }


def _copy_cover(source, target):
    if not source.cover:
        return
    try:
        with source.cover.open("rb") as file:
            target.cover.save(
                source.cover.name.rsplit("/", 1)[-1], ContentFile(file.read()), save=False
            )
    except OSError:  # the file is gone: the game's cover shows instead
        return
    target.cover_width, target.cover_height = source.cover_width, source.cover_height
    target.cover_source = source.cover_source


def move_to_releases(apps, schema_editor):
    Item = apps.get_model("collection", "Item")
    Release = apps.get_model("catalog", "Release")
    differing = Item.objects.exclude(
        edition_override="", region_override="", release_precision_override=""
    ).select_related("release", "library")
    for item in differing.order_by("created_at", "pk"):
        source, wanted = item.release, _wanted(item)
        edition = wanted.pop("edition")
        siblings = Release.objects.filter(work_id=source.work_id, platform_id=source.platform_id)
        target = siblings.filter(edition__iexact=edition, **wanted).order_by("created_at").first()
        if target is None:
            target = Release(
                work_id=source.work_id,
                platform_id=source.platform_id,
                edition=edition,
                sort_date=sort_date(
                    wanted["release_precision"], wanted["release_date"], wanted["release_date_end"]
                ),
                review_status="pending",
                created_by_id=item.library.owner_id,
                **wanted,
                **{name: getattr(source, name) for name in COPIED},
            )
            _copy_cover(source, target)
            target.save()
            target.developers.set(source.developers.all())
        if target.pk != source.pk:
            item.release = target
            item.save(update_fields=["release"])


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0029_measure_tones_again"),
        ("collection", "0013_play_states"),
    ]

    operations = [
        migrations.RunPython(move_to_releases, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name="item",
            name="edition_override",
        ),
        migrations.RemoveField(
            model_name="item",
            name="region_override",
        ),
        migrations.RemoveField(
            model_name="item",
            name="release_date_end_override",
        ),
        migrations.RemoveField(
            model_name="item",
            name="release_date_override",
        ),
        migrations.RemoveField(
            model_name="item",
            name="release_precision_override",
        ),
    ]
