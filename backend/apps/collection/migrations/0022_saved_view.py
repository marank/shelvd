import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    """`Overview` is called what it is: a saved view."""

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("collection", "0021_sold_and_valued"),
        # Reads the views under their old name.
        ("catalog", "0038_structured_values"),
    ]

    operations = [
        migrations.RenameModel("Overview", "SavedView"),
        migrations.AlterModelOptions(
            "SavedView",
            {
                "ordering": ["position", "name"],
                "verbose_name": "saved view",
                "verbose_name_plural": "saved views",
            },
        ),
        migrations.AlterField(
            "SavedView",
            "library",
            models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="saved_views",
                to="collection.library",
            ),
        ),
        migrations.AlterField(
            "SavedView",
            "user",
            models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="saved_views",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
    ]
