import apps.collection.models.item
from django.db import migrations, models


def keep_texts(apps, schema_editor):
    """What a game is about is said at the game or the release. A copy that had such a text
    keeps it under "more about this copy", below what is there in that language already."""
    Item = apps.get_model("collection", "Item")
    for item in Item.objects.exclude(summaries={}).order_by("pk").iterator():
        remarks = dict(item.remarks or {})
        for code, text in (item.summaries or {}).items():
            there = [part for part in (remarks.get(code, ""), text) if part and part.strip()]
            if there:
                remarks[code] = "\n\n".join(there)
        if remarks != item.remarks:
            item.remarks = remarks
            item.save(update_fields=["remarks"])


class Migration(migrations.Migration):
    dependencies = [("collection", "0019_item_descriptions")]

    operations = [
        migrations.RunPython(keep_texts, migrations.RunPython.noop),
        migrations.RemoveField("item", "summaries"),
        migrations.RenameField("item", "source_ids", "external_ids"),
        migrations.RenameField("item", "title_override", "title"),
        migrations.RenameField("item", "cover_override_width", "cover_width"),
        migrations.RenameField("item", "cover_override_height", "cover_height"),
        migrations.RenameField("item", "cover_override", "cover"),
        migrations.AlterField(
            "item",
            "cover",
            models.ImageField(
                blank=True,
                height_field="cover_height",
                upload_to=apps.collection.models.item.item_cover_upload_to,
                width_field="cover_width",
            ),
        ),
        migrations.AddField(
            "item", "cover_source", models.CharField(blank=True, max_length=30)
        ),
    ]
