"""Fetches the scores, times to beat and trailers of every matched game from IGDB – what
the scheduler does once a week, at once.

python manage.py refresh_games
"""

from __future__ import annotations

from typing import Any

from django.core.management.base import BaseCommand, CommandError

from ...services import updates
from ...services.integrations import config


class Command(BaseCommand):
    help = "Fetch scores, times to beat and trailers of every matched game from IGDB."

    def handle(self, *args: Any, **options: Any) -> None:
        if not config(updates.KEY).active:
            raise CommandError("The integration 'igdb' is switched off.")
        self.stdout.write(f"{updates.refresh_games()} games refreshed.")
