"""Corrects dates of games and releases that were taken from IGDB as an exact day although
it only knows the year, quarter or month.

python manage.py correct_dates            # dry run: what would change
python manage.py correct_dates --apply    # write it
"""

from __future__ import annotations

from argparse import ArgumentParser
from typing import Any

from django.core.management.base import BaseCommand, CommandError

from ...services import date_corrections
from ...services.integrations import config
from ...services.updates import KEY
from ...sources import ProviderError


class Command(BaseCommand):
    help = "Correct dates IGDB only knows roughly but that were stored as an exact day."

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("--apply", action="store_true", help="Write the changes.")

    def handle(self, *args: Any, **options: Any) -> None:
        if not config(KEY).active:
            raise CommandError("The integration 'igdb' is switched off.")
        try:
            found = date_corrections.find()
        except ProviderError as exc:
            raise CommandError(str(exc)) from exc
        for c in found:
            level = c.entry._meta.model_name
            self.stdout.write(f"[{level}] {c.entry}: {c.was} → {c.start} ({c.precision})")
        if options["apply"]:
            date_corrections.apply(found)
        done = "corrected" if options["apply"] else "would be corrected (--apply writes them)"
        self.stdout.write(f"{len(found)} dates {done}")
