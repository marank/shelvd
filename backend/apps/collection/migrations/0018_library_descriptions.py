"""One description per language: the text there is goes under the site's language."""

from typing import Any

from django.conf import settings
from django.db import migrations, models


def forwards(apps: Any, schema_editor: Any) -> None:
    model = apps.get_model("collection", "Library")
    code = str(settings.LANGUAGE_CODE).split("-")[0]
    for entry in model.objects.exclude(description="").order_by("pk"):
        if text := entry.description.strip():
            entry.descriptions = {code: text}
            entry.save(update_fields=["descriptions"])


def backwards(apps: Any, schema_editor: Any) -> None:
    model = apps.get_model("collection", "Library")
    for entry in model.objects.exclude(descriptions={}).order_by("pk"):
        texts = entry.descriptions
        entry.description = texts.get(settings.LANGUAGE_CODE) or next(iter(texts.values()))
        entry.save(update_fields=["description"])


class Migration(migrations.Migration):
    dependencies = [("collection", "0017_overview_show_folders")]

    operations = [
        migrations.AddField(
            model_name="library",
            name="descriptions",
            field=models.JSONField(blank=True, default=dict, verbose_name="descriptions"),
        ),
        migrations.RunPython(forwards, backwards),
        migrations.RemoveField(model_name="library", name="description"),
    ]
