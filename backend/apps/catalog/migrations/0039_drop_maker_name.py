from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("catalog", "0038_structured_values")]

    operations = [
        migrations.RemoveField("platform", "maker_name"),
        migrations.AlterModelOptions(
            "platform",
            {
                "ordering": [
                    models.F("manufacturer__name").asc(nulls_first=True),
                    "release_year",
                    "name",
                ],
                "verbose_name": "platform",
                "verbose_name_plural": "platforms",
            },
        ),
    ]
