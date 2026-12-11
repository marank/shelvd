"""System checks: every model defined in our own apps must use a UUID primary key, and
add-on packages that were left out are named when the server starts."""

from collections.abc import Sequence
from typing import Any

from django.apps import AppConfig, apps
from django.conf import settings
from django.core import checks
from django.db import models


@checks.register(checks.Tags.models)
def uuid_primary_keys(
    app_configs: Sequence[AppConfig] | None = None, **kwargs: Any
) -> list[checks.CheckMessage]:
    errors: list[checks.CheckMessage] = []
    configs = app_configs or apps.get_app_configs()
    for config in configs:
        if not config.name.startswith("apps."):
            continue
        for model in config.get_models():
            if model._meta.proxy or not model._meta.managed:
                continue
            if not isinstance(model._meta.pk, models.UUIDField):
                errors.append(
                    checks.Error(
                        f"{model._meta.label} must use a UUID primary key.",
                        hint="Inherit from apps.core.models.UUIDModel (or TimeStampedModel).",
                        obj=model,
                        id="core.E001",
                    )
                )
    return errors


@checks.register()
def addon_packages_left_out(
    app_configs: Sequence[AppConfig] | None = None, **kwargs: Any
) -> list[checks.CheckMessage]:
    reasons = {
        "manifest": "its addon.toml is missing or not valid",
        "version": "it was written for other shelvd versions",
        "builtin": "this image already contains an add-on of that name",
        "archive": "the file is no zip archive, or not one that is safe to unpack",
        "duplicate": "another package of that name is there already",
    }
    return [
        checks.Warning(
            f"Add-on package '{package.name}' is left out: {reasons[package.problem]}"
            + (f" ({package.requires})." if package.problem == "version" else "."),
            hint=f"See {package.folder}; shelvd runs without it.",
            id="core.W002",
        )
        for package in settings.ADDON_PACKAGES
        if not package.loaded
    ]
