import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def drop_empty_facts(apps, schema_editor):
    """Searches at HowLongToBeat that found nothing: the site isn't asked any more, so
    they would say so forever. What was found there stays."""
    apps.get_model("catalog", "WorkFact").objects.filter(source="hltb", status="missing").delete()


class Migration(migrations.Migration):
    dependencies = [("catalog", "0035_first_release_precision")]

    operations = [
        migrations.RenameField("barcode", "confirmed_by", "created_by"),
        migrations.AlterField(
            "barcode",
            "created_by",
            models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="+",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            "work", "cover_source", models.CharField(blank=True, max_length=30)
        ),
        migrations.RunPython(drop_empty_facts, migrations.RunPython.noop),
    ]
