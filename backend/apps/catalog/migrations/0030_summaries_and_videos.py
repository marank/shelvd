"""One description per language for games, as for companies and platforms, and a game's
videos. The old single text goes under the language it is written in: Wikipedia texts say
so in their source line, anything else is told by its small words."""

import re
import uuid
from typing import Any

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

WORDS = {
    "de": {"der", "die", "das", "und", "ist", "ein", "eine", "in", "im", "mit", "von", "auf",
           "für", "den", "dem", "des", "zu", "sich", "nicht", "als", "wird", "du", "aus"},
    "en": {"the", "a", "an", "and", "is", "in", "of", "to", "with", "for", "on", "you", "your",
           "as", "by", "from", "that", "this", "it", "are", "was", "its", "their"},
}  # fmt: skip


def language_of(text: str) -> str:
    if text.rstrip().endswith("Quelle: Wikipedia, CC BY-SA 4.0"):
        return "de"
    if text.rstrip().endswith("Source: Wikipedia, CC BY-SA 4.0"):
        return "en"
    words = re.findall(r"[a-zäöüß]+", text.lower())
    german, english = (sum(word in WORDS[code] for word in words) for code in ("de", "en"))
    if german != english:
        return "de" if german > english else "en"
    return str(settings.LANGUAGE_CODE).split("-")[0]


def forwards(apps: Any, schema_editor: Any) -> None:
    Work = apps.get_model("catalog", "Work")
    for work in Work.objects.exclude(summary="").only("summary", "summaries").iterator():
        if work.summary.strip():
            work.summaries = {language_of(work.summary): work.summary}
            work.save(update_fields=["summaries"])


def backwards(apps: Any, schema_editor: Any) -> None:
    Work = apps.get_model("catalog", "Work")
    for work in Work.objects.exclude(summaries={}).only("summary", "summaries").iterator():
        texts = work.summaries
        work.summary = texts.get(settings.LANGUAGE_CODE) or next(iter(texts.values()))
        work.save(update_fields=["summary"])


class Migration(migrations.Migration):
    dependencies = [("catalog", "0029_measure_tones_again")]

    operations = [
        migrations.AddField(
            model_name="work",
            name="summaries",
            field=models.JSONField(blank=True, default=dict, verbose_name="descriptions"),
        ),
        migrations.RunPython(forwards, backwards),
        migrations.RemoveField(model_name="work", name="summary"),
        migrations.CreateModel(
            name="WorkVideo",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid7, editable=False, primary_key=True, serialize=False
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("youtube_id", models.CharField(max_length=20)),
                ("name", models.CharField(blank=True, max_length=200)),
                ("source", models.CharField(default="manual", max_length=20)),
                ("hidden", models.BooleanField(default=False)),
                ("position", models.PositiveIntegerField(default=0)),
                (
                    "work",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="videos",
                        to="catalog.work",
                    ),
                ),
            ],
            options={
                "verbose_name": "video",
                "verbose_name_plural": "videos",
                "ordering": ["position", "created_at"],
                "constraints": [
                    models.UniqueConstraint(
                        fields=("work", "youtube_id"), name="unique_video_per_work"
                    )
                ],
            },
        ),
    ]
