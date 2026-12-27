"""Proposals that are still open name the language of a game's description now."""

from typing import Any

from django.conf import settings
from django.db import migrations


def forwards(apps: Any, schema_editor: Any) -> None:
    ChangeSet = apps.get_model("assistant", "ChangeSet")
    name = f"summary_{str(settings.LANGUAGE_CODE).split('-')[0]}"
    for change_set in ChangeSet.objects.filter(status="open").order_by("pk"):
        entries = [entry for entry in change_set.entries if "summary" in entry.get("set", {})]
        for entry in entries:
            entry["set"][name] = entry["set"].pop("summary")
        if entries:
            change_set.save(update_fields=["entries"])


class Migration(migrations.Migration):
    dependencies = [("assistant", "0005_changeset_view")]

    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
