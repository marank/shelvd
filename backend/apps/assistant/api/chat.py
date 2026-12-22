"""Asking the assistant in the app (session auth). The conversation is the browser's."""

from collections.abc import Iterator

from django.http import HttpRequest, StreamingHttpResponse
from ninja import Router

from apps.accounts.api.auth import current_user
from apps.collection.services.access import get_library
from apps.core.api.errors import ErrorOut
from apps.providers.sources.registry import assistant_source

from ..schemas import AskEvent, AskIn, AssistantStatusOut, GameCard, WebSource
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


def _lines(events: Iterator[chat.Event]) -> Iterator[str]:
    for event in events:
        if isinstance(event, chat.Step):
            line = AskEvent(type="step", text=event.text)
        elif isinstance(event, chat.Failed):
            line = AskEvent(type="error", text=event.text, remaining=event.remaining)
        else:
            line = AskEvent(
                type="answer",
                text=event.text,
                games=[GameCard.model_validate(game, from_attributes=True) for game in event.games],
                changes=event.changes,
                sources=[WebSource(url=page.url, title=page.title) for page in event.sources],
                remaining=event.remaining,
            )
        yield line.model_dump_json() + "\n"


@router.post(
    "ask",
    response={200: AskEvent, 400: ErrorOut, 403: ErrorOut, 404: ErrorOut, 429: ErrorOut},
)
def ask(request: HttpRequest, payload: AskIn) -> StreamingHttpResponse:
    """One question about a library, with the conversation so far. The answer comes as it
    is made, one JSON object per line (`AskEvent`): what the assistant looks up, then its
    answer – or why there is none; a question that can't be asked at all is refused with
    a status instead. Takes as long as the model needs, up to a few minutes."""
    user = current_user(request)
    library = get_library(user, payload.library_id)
    response = StreamingHttpResponse(
        _lines(chat.ask(user, library, payload.messages)),
        content_type="application/x-ndjson",
    )
    # Each line is to reach the browser as it is written (nginx would collect them).
    response["Cache-Control"] = "no-cache"
    response["X-Accel-Buffering"] = "no"
    return response
