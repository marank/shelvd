from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class PlayConfig(AppConfig):
    """How far a person is with a game on a platform – theirs alone, in no library."""

    name = "apps.play"
    label = "play"
    verbose_name = _("Play")

    def ready(self) -> None:
        from . import receivers  # noqa: F401
