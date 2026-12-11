from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class HelloConfig(AppConfig):
    """The sample add-on: one model, one endpoint, one page (examples/addon-hello)."""

    name = "addons.hello"
    label = "hello"
    verbose_name = _("Hello")
    # Mounted by shelvd's config/api.py (see backend/addons/__init__.py there).
    api_routers = (("/hello", "addons.hello.api:router"),)
