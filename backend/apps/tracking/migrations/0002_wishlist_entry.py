import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    """`Tracking` is called what it is: an entry of somebody's wishlist."""

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("tracking", "0001_initial"),
        # Earlier data migrations read the entries under their old name.
        ("collection", "0022_saved_view"),
    ]

    operations = [
        migrations.RemoveConstraint("Tracking", "unique_user_tracking"),
        migrations.RenameModel("Tracking", "WishlistEntry"),
        migrations.AddConstraint(
            "WishlistEntry",
            models.UniqueConstraint(fields=["user", "release"], name="unique_user_wish"),
        ),
        migrations.AlterModelOptions(
            "WishlistEntry",
            {
                "ordering": ["release__sort_date", "created_at"],
                "verbose_name": "wishlist entry",
                "verbose_name_plural": "wishlist entries",
            },
        ),
        migrations.AlterField(
            "WishlistEntry",
            "library",
            models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="wishlist_entries",
                to="collection.library",
            ),
        ),
        migrations.AlterField(
            "WishlistEntry",
            "release",
            models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="wishlist_entries",
                to="catalog.release",
            ),
        ),
        migrations.AlterField(
            "WishlistEntry",
            "user",
            models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="wishlist_entries",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
    ]
