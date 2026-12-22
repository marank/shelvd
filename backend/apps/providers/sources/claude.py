"""Claude (Anthropic's Messages API) as the app's assistant.

The model reads the collection only through the tools it is handed; the loop below runs
them and sends the results back until the model has its answer. Nothing is kept at the
service beyond its own retention, and nothing but the conversation and the tools' results
is sent.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Generator
from typing import Any

import anthropic
from django.utils.translation import gettext as _

from ..services.integrations import Config, config
from .base import (
    WEB_SEARCH,
    ChatAnswer,
    ChatStep,
    ChatTurn,
    ProviderError,
    ToolOutcome,
    ToolSpec,
    WebPage,
)

DEFAULT_MODEL = "claude-opus-5-5"
# These decline a request now and then where another model would answer; the service can
# hand such a request to that model by itself.
WITH_FALLBACK = (
    "claude-fable-5-2",
    "claude-fable-5-1",
    "claude-opus-5-5",
    "claude-opus-5",
    "claude-sonnet-5-5",
)
FALLBACK_BETA = "server-side-fallback-2026-07-01"
MAX_TOKENS = 16000
# Requests per question: the model looks things up a number of times, not forever. A round
# may hold several tool calls; what really ends a long question is DEADLINE.
MAX_ROUNDS = 16
REQUEST_TIMEOUT = 90.0  # seconds, one request
DEADLINE = 150.0  # seconds, the whole question (the web server waits 180)
# The service's own web search. The basic version: every model takes it, and the model
# calls it directly – the later ones filter results with code run in a container, which
# a paused turn would have to carry along.
WEB_TOOL = "web_search_20250305"


class ClaudeSource:
    name = "claude"

    def __init__(self, cfg: Config | None = None, client: Any = None) -> None:
        self.cfg = cfg or config("claude")
        self._client = client

    def enabled(self) -> bool:
        return self.cfg.active

    @property
    def model(self) -> str:
        return str(self.cfg.value("model") or DEFAULT_MODEL).strip()

    def client(self) -> Any:
        if self._client is None:
            self._client = anthropic.Anthropic(
                api_key=str(self.cfg.value("api_key") or ""),
                timeout=REQUEST_TIMEOUT,
                max_retries=1,
            )
        return self._client

    def _create(self, **request: Any) -> Any:
        if self.model in WITH_FALLBACK:
            request |= {"betas": [FALLBACK_BETA], "fallbacks": "default"}
        try:
            return self.client().beta.messages.create(model=self.model, **request)
        except anthropic.AuthenticationError as exc:
            raise ProviderError(_("Claude did not accept the API key.")) from exc
        except anthropic.PermissionDeniedError as exc:
            raise ProviderError(_("The API key may not use this model.")) from exc
        except anthropic.NotFoundError as exc:
            raise ProviderError(_("Claude does not know the model “%s”.") % self.model) from exc
        except anthropic.RateLimitError as exc:
            raise ProviderError(_("Claude is busy or the key's limit is reached.")) from exc
        except anthropic.BadRequestError as exc:
            raise RefusedError(f"Claude request failed (400): {exc.message}") from exc
        except anthropic.APIStatusError as exc:
            raise ProviderError(
                f"Claude request failed ({exc.status_code}): {exc.message}"
            ) from exc
        except anthropic.APIConnectionError as exc:
            raise ProviderError(_("Claude could not be reached.")) from exc

    def _ask(
        self,
        request: dict[str, Any],
        offered: list[dict[str, Any]],
        web: list[dict[str, Any]],
        *,
        first: bool,
    ) -> tuple[Any, list[dict[str, Any]]]:
        """One request, and the web tool to go on with."""
        try:
            return self._create(tools=offered + web, **request), web
        except RefusedError:
            # The key's organization may have web search switched off, or the service
            # may not take it with this request: the question is answered without it.
            # Later a search may already be part of the exchange, which then needs it.
            if not web or not first:
                raise
            return self._create(tools=offered, **request), []

    def answer(
        self,
        system: str,
        turns: list[ChatTurn],
        tools: list[ToolSpec],
        run_tool: Callable[[str, dict[str, Any]], ToolOutcome],
        output_schema: dict[str, Any],
        web_searches: int = 0,
    ) -> Generator[ChatStep, None, ChatAnswer]:
        messages: list[dict[str, Any]] = [
            {"role": turn.role, "content": turn.text} for turn in turns
        ]
        offered: list[dict[str, Any]] = [
            {"name": t.name, "description": t.description, "input_schema": t.input_schema}
            for t in tools
        ]
        web = _web_tool(web_searches)
        pages: dict[str, WebPage] = {}
        spent_in = spent_out = 0
        started = time.monotonic()
        for round_ in range(MAX_ROUNDS):
            if time.monotonic() - started > DEADLINE:
                break
            request: dict[str, Any] = {
                "max_tokens": MAX_TOKENS,
                "system": system,
                "messages": messages,
                "output_config": {
                    "effort": "medium",
                    "format": {"type": "json_schema", "schema": output_schema},
                },
                # The growing exchange is re-sent each round: what was sent before is cached.
                "cache_control": {"type": "ephemeral"},
            }
            response, web = self._ask(request, offered, web, first=not round_)
            spent_in += response.usage.input_tokens
            spent_out += response.usage.output_tokens
            for found in _pages(response.content):
                pages.setdefault(found.url, found)
            if _goes_on(response.stop_reason):
                # The whole content goes back as it came: its thinking belongs to the turn.
                messages.append({"role": "assistant", "content": response.content})
                yield from _searches(response.content)
                results = yield from _run(response.content, run_tool)
                if results:
                    messages.append({"role": "user", "content": results})
                continue
            text = "".join(block.text for block in response.content if block.type == "text")
            return ChatAnswer(
                text=text,
                input_tokens=spent_in,
                output_tokens=spent_out,
                pages=tuple(pages.values()),
            )
        raise ProviderError(_("That took too many steps. Ask something more specific."))

    def test(self) -> str:
        response = self._create(
            max_tokens=64,
            messages=[{"role": "user", "content": "Reply with the single word: ready"}],
            output_config={"effort": "low"},
        )
        return _("%(model)s answers.") % {"model": response.model}


class RefusedError(ProviderError):
    """The service did not take the request as it was put (400)."""


def _goes_on(reason: str | None) -> bool:
    """Whether the model wants another round – or why there is no answer."""
    if reason == "refusal":
        raise ProviderError(_("Claude declined to answer this."))
    if reason == "max_tokens":
        raise ProviderError(_("The answer got too long. Ask for less at once."))
    return reason in ("tool_use", "pause_turn")


def _run(
    content: list[Any], run_tool: Callable[[str, dict[str, Any]], ToolOutcome]
) -> Generator[ChatStep, None, list[dict[str, Any]]]:
    """Runs the calls of our tools in a response, each told before it runs."""
    results = []
    for call in content:
        if call.type == "tool_use":
            yield ChatStep(call.name, _arguments(call))
            results.append(_result(run_tool, call))
    return results


def _web_tool(searches: int) -> list[dict[str, Any]]:
    if searches <= 0:
        return []
    return [{"type": WEB_TOOL, "name": WEB_SEARCH, "max_uses": searches}]


def _searches(content: list[Any]) -> list[ChatStep]:
    """The web searches of a response, as steps: the service has already run them."""
    return [
        ChatStep(WEB_SEARCH, _arguments(block))
        for block in content
        if block.type == "server_tool_use" and block.name == WEB_SEARCH
    ]


def _pages(content: list[Any]) -> list[WebPage]:
    """The pages the searches in a response found. A search that failed has no list."""
    found = []
    for block in content:
        results = getattr(block, "content", None)
        if block.type != "web_search_tool_result" or not isinstance(results, list):
            continue
        for result in results:
            url = str(getattr(result, "url", "") or "")
            if url.startswith(("https://", "http://")):
                found.append(WebPage(url, str(getattr(result, "title", "") or "")))
    return found


def _arguments(call: Any) -> dict[str, Any]:
    return call.input if isinstance(call.input, dict) else {}


def _result(run_tool: Callable[[str, dict[str, Any]], ToolOutcome], call: Any) -> dict[str, Any]:
    outcome = run_tool(call.name, _arguments(call))
    return {
        "type": "tool_result",
        "tool_use_id": call.id,
        "content": outcome.text,
        "is_error": outcome.is_error,
    }
