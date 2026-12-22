from django.apps.registry import Apps
from django.db import migrations
from django.db.backends.base.schema import BaseDatabaseSchemaEditor


def remove(apps: Apps, schema_editor: BaseDatabaseSchemaEditor) -> None:
    """The integration goes; the play times read through it stay (catalog.WorkFact)."""
    apps.get_model("providers", "Integration").objects.filter(key="hltb").delete()


class Migration(migrations.Migration):
    dependencies = [("providers", "0002_remove_upcitemdb")]

    operations = [migrations.RunPython(remove, migrations.RunPython.noop)]
