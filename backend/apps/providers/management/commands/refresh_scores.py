"""Fetches the critics' and players' scores of every matched game from IGDB – what the
scheduler does once a week, at once.

python manage.py refresh_scores
"""

from __future__ import annotations

from typing import Any

from django.core.management.base import BaseCommand, CommandError

from ...services import scores
from ...services.integrations import config


class Command(BaseCommand):
    help = "Fetch the scores of every matched game from IGDB."

    def handle(self, *args: Any, **options: Any) -> None:
        if not config(scores.KEY).active:
            raise CommandError("The integration 'igdb' is switched off.")
        self.stdout.write(f"Scores asked for {scores.refresh_scores()} games.")
