from django.db import migrations

# Kept by each device itself, or gone with the pages they were for.
OLD = ("collapsed", "platform_layout", "term_layout")


def drop_old(apps, schema_editor):
    for entry in apps.get_model("accounts", "Preferences").objects.order_by("pk"):
        kept = {key: value for key, value in entry.values.items() if key not in OLD}
        if kept != entry.values:
            entry.values = kept
            entry.save(update_fields=["values"])


class Migration(migrations.Migration):
    dependencies = [("accounts", "0003_preferences")]

    operations = [migrations.RunPython(drop_old, migrations.RunPython.noop)]
