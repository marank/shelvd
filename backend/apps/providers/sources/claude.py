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
from .base import ChatAnswer, ChatStep, ChatTurn, ProviderError, ToolOutcome, ToolSpec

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
        except anthropic.APIStatusError as exc:
            raise ProviderError(
                f"Claude request failed ({exc.status_code}): {exc.message}"
            ) from exc
        except anthropic.APIConnectionError as exc:
            raise ProviderError(_("Claude could not be reached.")) from exc

    def answer(
        self,
        system: str,
        turns: list[ChatTurn],
        tools: list[ToolSpec],
        run_tool: Callable[[str, dict[str, Any]], ToolOutcome],
        output_schema: dict[str, Any],
    ) -> Generator[ChatStep, None, ChatAnswer]:
        messages: list[dict[str, Any]] = [
            {"role": turn.role, "content": turn.text} for turn in turns
        ]
        spent_in = spent_out = 0
        started = time.monotonic()
        for _round in range(MAX_ROUNDS):
            if time.monotonic() - started > DEADLINE:
                break
            response = self._create(
                max_tokens=MAX_TOKENS,
                system=system,
                messages=messages,
                tools=[
                    {"name": t.name, "description": t.description, "input_schema": t.input_schema}
                    for t in tools
                ],
                output_config={
                    "effort": "medium",
                    "format": {"type": "json_schema", "schema": output_schema},
                },
                # The growing exchange is re-sent each round: what was sent before is cached.
                cache_control={"type": "ephemeral"},
            )
            spent_in += response.usage.input_tokens
            spent_out += response.usage.output_tokens
            reason = response.stop_reason
            if reason == "refusal":
                raise ProviderError(_("Claude declined to answer this."))
            if reason == "max_tokens":
                raise ProviderError(_("The answer got too long. Ask for less at once."))
            if reason in ("tool_use", "pause_turn"):
                # The whole content goes back as it came: its thinking belongs to the turn.
                messages.append({"role": "assistant", "content": response.content})
                calls = [block for block in response.content if block.type == "tool_use"]
                results = []
                for tool_call in calls:
                    yield ChatStep(tool_call.name, _arguments(tool_call))
                    results.append(_result(run_tool, tool_call))
                if results:
                    messages.append({"role": "user", "content": results})
                continue
            text = "".join(block.text for block in response.content if block.type == "text")
            return ChatAnswer(text=text, input_tokens=spent_in, output_tokens=spent_out)
        raise ProviderError(_("That took too many steps. Ask something more specific."))

    def test(self) -> str:
        response = self._create(
            max_tokens=64,
            messages=[{"role": "user", "content": "Reply with the single word: ready"}],
            output_config={"effort": "low"},
        )
        return _("%(model)s answers.") % {"model": response.model}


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
