"""A release date has no free start and end any more: one that had becomes the shortest
period holding both – a day, month, quarter, half or year."""

import calendar
from datetime import date

from django.db import migrations, models


def _within(start, end):
    """Precision, first day and last day of the shortest period from start to end."""
    if start == end:
        return "day", start, start
    for precision, length in (("month", 1), ("quarter", 3), ("half", 6), ("year", 12)):
        first = (start.month - 1) // length * length + 1
        last = first + length - 1
        until = date(start.year, last, calendar.monthrange(start.year, last)[1])
        if end <= until:
            return precision, date(start.year, first, 1), until
    # Over the turn of a year: the year it is surely out in, as it was sorted before.
    return "year", date(end.year, 1, 1), date(end.year, 12, 31)


def replace_windows(apps, schema_editor):
    Release = apps.get_model("catalog", "Release")
    for release in Release.objects.filter(release_precision="window").order_by("pk"):
        start = release.release_date
        if start is None:
            release.release_precision = "day"
        else:
            end = max(release.release_date_end or start, start)
            release.release_precision, release.release_date, release.sort_date = _within(start, end)
        release.save(update_fields=["release_precision", "release_date", "sort_date"])


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0032_frame_graphic"),
        ("collection", "0014_copies_differ_in_title_and_cover"),  # still reads the end
    ]

    operations = [
        migrations.RunPython(replace_windows, migrations.RunPython.noop),
        migrations.RemoveField(model_name="release", name="release_date_end"),
        migrations.AlterField(
            model_name="release",
            name="release_precision",
            field=models.CharField(
                choices=[
                    ("day", "Day"),
                    ("week", "Week"),
                    ("month", "Month"),
                    ("quarter", "Quarter"),
                    ("half", "Half"),
                    ("year", "Year"),
                    ("tba", "Tba"),
                ],
                default="day",
                max_length=10,
            ),
        ),
    ]
