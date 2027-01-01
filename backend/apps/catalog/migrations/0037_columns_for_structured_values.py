"""Room for what 0038 makes of free text: a platform's manufacturer as a company, a genre's
names per language, the age a rating says."""

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("catalog", "0036_created_by_and_cover_source")]

    operations = [
        # Its ordering names the field that is renamed; 0039 sets the new one.
        migrations.AlterModelOptions(
            "platform", {"verbose_name": "platform", "verbose_name_plural": "platforms"}
        ),
        migrations.RenameField("platform", "manufacturer", "maker_name"),
        migrations.AddField(
            "platform",
            "manufacturer",
            models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="platforms",
                to="catalog.company",
            ),
        ),
        migrations.AddField(
            "genre",
            "names",
            models.JSONField(blank=True, default=dict, verbose_name="names"),
        ),
        migrations.AddField(
            "genre",
            "aliases",
            models.JSONField(blank=True, default=list, verbose_name="also known as"),
        ),
        migrations.AddField(
            "release",
            "minimum_age",
            models.PositiveSmallIntegerField(blank=True, editable=False, null=True),
        ),
    ]
