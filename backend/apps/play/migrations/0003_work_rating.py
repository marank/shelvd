import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def owner(to):
    return models.ForeignKey(
        on_delete=django.db.models.deletion.CASCADE, related_name="work_ratings", to=to
    )


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0035_first_release_precision"),
        ("play", "0002_ratings"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RemoveConstraint("PlayRating", "unique_user_play_rating"),
        migrations.RemoveConstraint("PlayRating", "play_rating_1_to_10"),
        migrations.RenameModel("PlayRating", "WorkRating"),
        migrations.AlterField("WorkRating", "user", owner(settings.AUTH_USER_MODEL)),
        migrations.AlterField("WorkRating", "work", owner("catalog.work")),
        migrations.AddConstraint(
            "WorkRating",
            models.UniqueConstraint(fields=("user", "work"), name="unique_user_work_rating"),
        ),
        migrations.AddConstraint(
            "WorkRating",
            models.CheckConstraint(
                condition=models.Q(("rating__gte", 1), ("rating__lte", 10)),
                name="work_rating_1_to_10",
            ),
        ),
    ]
