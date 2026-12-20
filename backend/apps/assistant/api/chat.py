"""Asking the assistant in the app (session auth). The conversation is the browser's."""

from django.http import HttpRequest
from ninja import Router

from apps.accounts.api.auth import current_user
from apps.collection.services.access import get_library
from apps.core.api.errors import ErrorOut
from apps.providers.sources.registry import assistant_source

from ..schemas import AskIn, AskOut, AssistantStatusOut
from ..services import chat

router = Router(tags=["assistant"])


@router.get("status", response=AssistantStatusOut)
def status(request: HttpRequest) -> dict[str, object]:
    """Whether there is an assistant to ask, and how many questions are left today."""
    enabled = assistant_source() is not None
    return {
        "enabled": enabled,
        "limit": chat.limit() if enabled else 0,
        "remaining": chat.remaining(current_user(request)) if enabled else 0,
    }


@router.post(
    "ask",
    response={
        200: AskOut,
        400: ErrorOut,
        403: ErrorOut,
        404: ErrorOut,
        429: ErrorOut,
        502: ErrorOut,
    },
)
def ask(request: HttpRequest, payload: AskIn) -> chat.Answer:
    """One question about a library, with the conversation so far. Takes as long as the
    model needs to look things up – up to a few minutes."""
    user = current_user(request)
    library = get_library(user, payload.library_id)
    return chat.ask(user, library, payload.messages)
