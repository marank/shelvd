from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class AssistantConfig(AppConfig):
    """What an AI model may ask about a person's collection: read-only tools, offered to
    outside models as an MCP server (personal access tokens)."""

    name = "apps.assistant"
    label = "assistant"
    verbose_name = _("Assistant")

    def ready(self) -> None:
        from apps.providers.sources.registry import register_testable

        from .services.mcp import SelfTest

        register_testable("mcp", SelfTest)
