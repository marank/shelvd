from django.apps import apps
from django.db import models

from apps.core.checks import uuid_primary_keys


def test_uuid_check_flags_integer_pk() -> None:
    class IntPk(models.Model):  # noqa: DJ008
        class Meta:
            app_label = "core"

    try:
        errors = uuid_primary_keys([apps.get_app_config("core")])
        assert [e.id for e in errors] == ["core.E001"]
    finally:
        del apps.all_models["core"]["intpk"]
        apps.clear_cache()
