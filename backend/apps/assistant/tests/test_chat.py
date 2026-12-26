import json
from collections.abc import Callable, Generator
from types import SimpleNamespace
from typing import Any

import anthropic
import httpx2
import pytest
from django.utils import translation

from apps.accounts.models import User
from apps.assistant.models import Usage
from apps.assistant.services import chat
from apps.catalog.models import WorkFact
from apps.collection.models import Item, Library
from apps.play.models import PlayState
from apps.providers.services import integrations
from apps.providers.sources import claude, registry
from apps.providers.sources.base import (
    ChatAnswer,
    ChatStep,
    ChatTurn,
    ProviderError,
    ToolOutcome,
    ToolSpec,
    WebPage,
)
from apps.providers.sources.claude import ClaudeSource

Script = Callable[[Callable[[str, dict[str, Any]], ToolOutcome]], dict[str, Any] | str]


class FakeAssistant:
    """A model that does what the test tells it: call tools, then answer."""

    name = "fake"

    def __init__(self, script: Script) -> None:
        self.script = script
        self.seen: dict[str, Any] = {}
        self.pages: tuple[WebPage, ...] = ()  # what its web searches are to have found

    def enabled(self) -> bool:
        return True

    def answer(
        self,
        system: str,
        turns: list[ChatTurn],
        tools: list[ToolSpec],
        run_tool: Callable[[str, dict[str, Any]], ToolOutcome],
        output_schema: dict[str, Any],
        web_searches: int = 0,
    ) -> Generator[ChatStep, None, ChatAnswer]:
        self.seen = {
            "system": system,
            "turns": turns,
            "tools": tools,
            "schema": output_schema,
            "web_searches": web_searches,
        }
        used: list[ChatStep] = []

        def noting(name: str, arguments: dict[str, Any]) -> ToolOutcome:
            used.append(ChatStep(name, arguments))
            return run_tool(name, arguments)

        said = self.script(noting)
        yield from used
        text = said if isinstance(said, str) else json.dumps(said)
        return ChatAnswer(text=text, input_tokens=1200, output_tokens=300, pages=self.pages)


@pytest.fixture
def assistant(monkeypatch: pytest.MonkeyPatch) -> Callable[[Script], FakeAssistant]:
    def install(script: Script) -> FakeAssistant:
        fake = FakeAssistant(script)
        monkeypatch.setattr(chat, "assistant_source", lambda: fake)
        monkeypatch.setattr("apps.assistant.api.chat.assistant_source", lambda: fake)
        return fake

    return install


def events(response: Any) -> list[dict[str, Any]]:
    """The lines of an answer as it came."""
    assert response.status_code == 200, response.content
    assert response["Content-Type"] == "application/x-ndjson"
    assert response["X-Accel-Buffering"] == "no"
    return [json.loads(line) for line in b"".join(response.streaming_content).splitlines()]


def last(response: Any) -> dict[str, Any]:
    return events(response)[-1]


def question(library: Library, text: str = "Something short?") -> dict[str, Any]:
    return {"library_id": str(library.pk), "messages": [{"role": "user", "text": text}]}


def test_off_until_an_admin_sets_it_up(api: Any, library: Library) -> None:
    assert api.get("/assistant/status").json() == {"enabled": False, "limit": 0, "remaining": 0}
    assert api.post("/assistant/ask", question(library)).status_code == 404
    listed = {p["name"]: p for p in api.get("/lookup/providers").json()}
    assert (listed["claude"]["kind"], listed["claude"]["enabled"]) == ("assistant", False)
    # Switched on without a key it stays off.
    integrations.save("claude", enabled=True)
    assert registry.assistant_source() is None
    integrations.save("claude", enabled=True, secrets={"api_key": "sk-test"})
    assert isinstance(registry.assistant_source(), ClaudeSource)
    assert api.get("/assistant/status").json() == {"enabled": True, "limit": 30, "remaining": 30}
    assert "sk-test" not in json.dumps(api.get("/integrations").json())


def test_an_answer_with_cards_from_our_own_data(
    api: Any,
    user: User,
    library: Library,
    stocked: dict[str, Item],
    assistant: Callable[[Script], FakeAssistant],
) -> None:
    zelda, sonic = stocked["zelda"].release, stocked["sonic"].release
    WorkFact.objects.create(work=sonic.work, source="hltb", values={"main": 6})
    PlayState.objects.create(user=user, work=sonic.work, platform=sonic.platform, status="paused")
    Item.objects.filter(pk=stocked["zelda"].pk).update(purchase_price="59.99", notes="secret")
    results: list[ToolOutcome] = []

    def script(run_tool: Callable[[str, dict[str, Any]], ToolOutcome]) -> dict[str, Any]:
        results.append(run_tool("search_games", {"max_hours": 10}))
        results.append(run_tool("search_games", {"genre": "x"}))  # a mistake: told, not fatal
        results.append(run_tool("list_libraries", {}))  # not offered here
        found = json.loads(results[0].text)["games"][0]["id"]
        return {
            "text": "  Sonic Rush is short and you already started it.  ",
            "games": [
                {"id": found, "reason": "Six hours, and you paused it."},
                {"id": found, "reason": "said twice"},
                {"id": str(zelda.work_id), "reason": "Long, but great."},
                {"id": "not-an-id", "reason": "made up"},
                {"id": "00000000-0000-0000-0000-000000000000", "reason": "not on the shelf"},
            ],
        }

    fake = assistant(script)
    api.client.cookies["django_language"] = "en"
    told = events(api.post("/assistant/ask", question(library)))
    # What it looked up comes first, in words – also what it got wrong.
    assert [(event["type"], event["text"]) for event in told[:-1]] == [
        ("step", "Looking through your games: up to 10 h …"),
        ("step", "Looking through your games …"),
        ("step", "Looking something up …"),
    ]
    answer = told[-1]
    assert answer.pop("type") == "answer"
    assert answer["text"] == "Sonic Rush is short and you already started it."
    assert answer["remaining"] == 29
    assert answer["games"] == [
        {
            "id": str(sonic.work_id),
            "title": "Sonic Rush",
            "cover_url": None,
            "cover_aspect": None,
            "platforms": [sonic.platform.name],
            "hours": 6.0,
            "play_status": "paused",
            "reason": "Six hours, and you paused it.",
        },
        {
            "id": str(zelda.work_id),
            "title": "Zelda: Breath of the Wild",
            "cover_url": None,
            "cover_aspect": None,
            "platforms": [zelda.platform.name],
            "hours": None,
            "play_status": "unplayed",
            "reason": "Long, but great.",
        },
    ]
    # The model worked with the tools, as the asking person, in this library only.
    offered = [tool.name for tool in fake.seen["tools"]]
    assert offered[:3] == ["search_games", "get_game", "list_values"]
    assert "similar_games" not in offered
    assert "list_libraries" not in offered
    assert fake.seen["tools"][0].input_schema["type"] == "object"
    assert [r.is_error for r in results] == [False, True, True]
    assert "genre" in results[1].text
    assert "59.99" not in results[0].text
    assert "secret" not in results[0].text
    usage = Usage.objects.get(user=user)
    assert (usage.questions, usage.input_tokens, usage.output_tokens) == (1, 1200, 300)


def test_steps_say_what_is_looked_up_in_the_persons_language(
    api: Any,
    library: Library,
    stocked: dict[str, Item],
    assistant: Callable[[Script], FakeAssistant],
) -> None:
    zelda = stocked["zelda"].release.work

    def script(run_tool: Callable[[str, dict[str, Any]], ToolOutcome]) -> dict[str, Any]:
        run_tool("list_values", {"field": "genres"})
        wanted = {"query": " zelda ", "genres": ["RPG", 7], "platforms": ["Switch"]}
        run_tool("search_games", wanted | {"max_hours": 9.5})
        run_tool("search_games", {"series": ["x" * 400]})
        run_tool("get_game", {"game_id": str(zelda.pk)})
        run_tool("get_game", {"game_id": "nonsense"})
        run_tool("search_games", {"similar_to": str(zelda.pk)})
        run_tool("series_overview", {"name": "Zelda"})
        run_tool("play_history", {})
        run_tool("add_to_wishlist", {"title": "Hades"})
        run_tool("update_wishlist", {"entry_id": "nonsense"})
        return {"text": "ok", "games": []}

    assistant(script)
    api.client.cookies["django_language"] = "de"
    told = [event["text"] for event in events(api.post("/assistant/ask", question(library)))]
    assert told[:2] == [
        "Sieht nach, was die Bibliothek enthält …",
        "Durchsucht deine Spiele: „zelda“, RPG, Switch, bis 9.5 h …",
    ]
    assert len(told[2]) == 160
    assert told[2].endswith(" …")
    assert told[3:5] == [f"Liest zu {zelda.title} nach …", "Liest zu einem Spiel nach …"]
    assert told[5:8] == [
        f"Sucht Spiele wie {zelda.title} …",
        "Geht die Reihe Zelda durch …",
        "Sieht nach, was du gespielt hast …",
    ]
    assert told[8:10] == [
        "Sucht „Hades“ für deine Wunschliste …",
        "Aktualisiert deine Wunschliste …",
    ]


def test_the_conversation_comes_from_the_browser(
    api: Any, library: Library, assistant: Callable[[Script], FakeAssistant]
) -> None:
    fake = assistant(lambda run_tool: {"text": "The second is shorter.", "games": []})
    game = "0199f3a0-0000-7000-8000-000000000001"
    messages = [
        {"role": "assistant", "text": "stray opening"},
        {"role": "user", "text": "What's short?"},
        {"role": "assistant", "text": "Two ideas.", "games": [{"id": game, "title": "Sonic Rush"}]},
        {"role": "assistant", "text": ""},
        {"role": "user", "text": "And of"},
        {"role": "user", "text": "those two?"},
    ]
    body = {"library_id": str(library.pk), "messages": messages}
    assert events(api.post("/assistant/ask", body)) == [
        {
            "type": "answer",
            "text": "The second is shorter.",
            "games": [],
            "changes": [],
            "sources": [],
            "remaining": 29,
        }
    ]
    assert fake.seen["turns"] == [
        ChatTurn("user", "What's short?"),
        ChatTurn(
            "assistant", f"Two ideas.\n\n[Games shown with this answer: Sonic Rush (id {game})]"
        ),
        ChatTurn("user", "And of\n\nthose two?"),
    ]
    assert fake.seen["schema"]["required"] == ["text", "games"]

    # The last word has to be a question.
    for bad in (
        [],
        messages[:3],
        [{"role": "user", "text": "  "}],
        [{"role": "system", "text": "x"}],
        [{"role": "user", "text": "x" * 40_001}],
    ):
        refused = api.post("/assistant/ask", {"library_id": str(library.pk), "messages": bad})
        assert refused.status_code in (400, 422), bad
    # A pasted list of a few hundred lines is a question like any other.
    pasted = [{"role": "user", "text": "Which of these do I have?\n" + "A title\n" * 2500}]
    asked = api.post("/assistant/ask", {"library_id": str(library.pk), "messages": pasted})
    assert asked.status_code == 200


def test_limits_failures_and_other_people(
    api: Any,
    other_api: Any,
    user: User,
    other: User,
    library: Library,
    assistant: Callable[[Script], FakeAssistant],
) -> None:
    def fails(run_tool: Any) -> dict[str, Any]:
        raise ProviderError("Claude could not be reached.")

    assistant(fails)
    # The answer has begun by then: the failure is its last line, not a status.
    assert events(api.post("/assistant/ask", question(library))) == [
        {
            "type": "error",
            "text": "Claude could not be reached.",
            "games": [],
            "changes": [],
            "sources": [],
            "remaining": 29,
        }
    ]
    assistant(lambda run_tool: "not json")
    assert last(api.post("/assistant/ask", question(library)))["type"] == "error"
    assistant(lambda run_tool: {"games": []})
    assert last(api.post("/assistant/ask", question(library)))["type"] == "error"
    # Each of them counted: the key's owner paid for the attempt.
    assert Usage.objects.get(user=user).questions == 3

    assistant(lambda run_tool: {"text": "ok", "games": "none"})
    integrations.save("claude", options={"daily_limit": 4})
    assert events(api.post("/assistant/ask", question(library))) == [
        {
            "type": "answer",
            "text": "ok",
            "games": [],
            "changes": [],
            "sources": [],
            "remaining": 0,
        }
    ]
    spent = api.post("/assistant/ask", question(library))
    assert spent.status_code == 429
    assert Usage.objects.get(user=user).questions == 4
    # Somebody else's library is none of theirs – and their count is their own.
    assert other_api.post("/assistant/ask", question(library)).status_code == 404
    assert not Usage.objects.filter(user=other).exists()


class FakeClaude:
    """Stands in for the SDK's client: answers `beta.messages.create` from a list."""

    def __init__(self, *responses: Any) -> None:
        self.responses = list(responses)
        self.requests: list[dict[str, Any]] = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.create))

    def create(self, **request: Any) -> Any:
        self.requests.append({**request, "messages": list(request["messages"])})
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def said(stop_reason: str, *content: Any) -> Any:
    return SimpleNamespace(
        stop_reason=stop_reason,
        content=list(content),
        model="claude-opus-5-5",
        usage=SimpleNamespace(input_tokens=100, output_tokens=20),
    )


def text(value: str) -> Any:
    return SimpleNamespace(type="text", text=value)


def tool_use(call_id: str, name: str, arguments: Any) -> Any:
    return SimpleNamespace(type="tool_use", id=call_id, name=name, input=arguments)


def source(client: FakeClaude, **options: Any) -> ClaudeSource:
    integrations.save("claude", enabled=True, secrets={"api_key": "sk-test"}, options=options)
    return ClaudeSource(client=client)


def run(src: ClaudeSource, tool: Callable[[str, dict[str, Any]], ToolOutcome]) -> ChatAnswer:
    spec = ToolSpec("search_games", "Find games.", {"type": "object"})
    exchange = src.answer(
        "Be brief.", [ChatTurn("user", "Short?")], [spec], tool, {"type": "object"}
    )
    while True:
        try:
            step = next(exchange)
        except StopIteration as done:
            answer: ChatAnswer = done.value
            return answer
        assert step.name == "search_games"  # each call is told before it runs


def test_claude_runs_the_tools_until_it_has_an_answer(db: None) -> None:
    thinking = SimpleNamespace(type="thinking", thinking="", signature="sig")
    first = said(
        "tool_use",
        thinking,
        tool_use("t1", "search_games", {"max_hours": 10}),
        tool_use("t2", "search_games", "broken"),
    )
    client = FakeClaude(
        first, said("pause_turn"), said("end_turn", thinking, text('{"text": "Hi"}'))
    )
    calls: list[tuple[str, dict[str, Any]]] = []

    def tool(name: str, arguments: dict[str, Any]) -> ToolOutcome:
        calls.append((name, arguments))
        return ToolOutcome("nothing", is_error=not arguments)

    answer = run(source(client), tool)
    assert answer == ChatAnswer(text='{"text": "Hi"}', input_tokens=300, output_tokens=60)
    assert calls == [("search_games", {"max_hours": 10}), ("search_games", {})]

    request = client.requests[0]
    assert request["model"] == "claude-opus-5-5"
    assert request["system"] == "Be brief."
    assert request["messages"] == [{"role": "user", "content": "Short?"}]
    assert request["tools"] == [
        {"name": "search_games", "description": "Find games.", "input_schema": {"type": "object"}}
    ]
    assert request["output_config"]["format"] == {
        "type": "json_schema",
        "schema": {"type": "object"},
    }
    # A model that may decline gets the service's own way out.
    assert request["fallbacks"] == "default"
    assert request["betas"] == ["server-side-fallback-2026-07-01"]
    assert "thinking" not in request
    # Its turn goes back whole, with both results in one message.
    assert client.requests[1]["messages"][1] == {"role": "assistant", "content": first.content}
    assert client.requests[1]["messages"][2] == {
        "role": "user",
        "content": [
            {"type": "tool_result", "tool_use_id": "t1", "content": "nothing", "is_error": False},
            {"type": "tool_result", "tool_use_id": "t2", "content": "nothing", "is_error": True},
        ],
    }
    assert len(client.requests[2]["messages"]) == 4


def test_claude_stops_and_says_why(db: None, monkeypatch: pytest.MonkeyPatch) -> None:
    def nothing(name: str, arguments: dict[str, Any]) -> ToolOutcome:
        return ToolOutcome("nothing")

    for reason in ("refusal", "max_tokens"):
        with pytest.raises(ProviderError):
            run(source(FakeClaude(said(reason))), nothing)
    # A model that never stops asking is stopped …
    again = [said("tool_use", tool_use("t", "search_games", {})) for _ in range(claude.MAX_ROUNDS)]
    endless = FakeClaude(*again)
    with translation.override("en"), pytest.raises(ProviderError, match="too many steps"):
        run(source(endless), nothing)
    assert len(endless.requests) == claude.MAX_ROUNDS
    # … and so is one that takes too long.
    monkeypatch.setattr(claude, "DEADLINE", -1.0)
    late = FakeClaude(said("end_turn", text("{}")))
    with pytest.raises(ProviderError):
        run(source(late), nothing)
    assert late.requests == []


def test_claude_errors_become_ours_and_the_test_button_works(db: None) -> None:
    request = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")

    def status(kind: type[anthropic.APIStatusError], code: int) -> anthropic.APIStatusError:
        return kind("no", response=httpx2.Response(code, request=request), body=None)

    failures = (
        status(anthropic.AuthenticationError, 401),
        status(anthropic.PermissionDeniedError, 403),
        status(anthropic.NotFoundError, 404),
        status(anthropic.RateLimitError, 429),
        status(anthropic.InternalServerError, 500),
        anthropic.APIConnectionError(request=request),
    )
    for failure in failures:
        with pytest.raises(ProviderError):
            source(FakeClaude(failure)).test()

    # Another model, as an admin set it: no fallback is asked for where there is none.
    client = FakeClaude(said("end_turn", text("ready")))
    with translation.override("en"):
        assert source(client, model=" claude-haiku-5-5 ").test() == "claude-opus-5-5 answers."
    assert client.requests[0]["model"] == "claude-haiku-5-5"
    assert "fallbacks" not in client.requests[0]
    assert isinstance(ClaudeSource().client(), anthropic.Anthropic)


def test_changes_are_proposed_below_the_answer(
    api: Any,
    library: Library,
    stocked: dict[str, Item],
    assistant: Callable[[Script], FakeAssistant],
) -> None:
    kart = {"game_ids": [str(stocked["mk8"].release.work_id)]}

    def script(run_tool: Callable[[str, dict[str, Any]], ToolOutcome]) -> dict[str, Any]:
        unclear = run_tool("propose_changes", {"changes": [{**kart, "set": {"owner": "Robin"}}]})
        assert unclear.is_error
        first = run_tool("propose_changes", {"changes": [{**kart, "set": {"notes": "Hieko"}}]})
        run_tool(
            "propose_changes",
            {
                "changes": [{**kart, "set": {"notes": "Robin"}}],
                "replaces": json.loads(first.text)["proposal_id"],
            },
        )
        return {"text": "Prepared.", "games": []}

    fake = assistant(script)
    lines = events(api.post("/assistant/ask", question(library, "Note Robin")))
    assert lines[0]["type"] == "step"
    # Only the one that still stands.
    [proposal] = lines[-1]["changes"]
    entries = api.get(f"/assistant/changes/{proposal}").json()["entries"]
    assert entries[0]["fields"][0]["new"][0]["name"] == "Robin"
    stocked["mk8"].refresh_from_db()
    assert stocked["mk8"].notes == ""

    # The next question tells the model what became of it.
    asked = question(library, "Note Robin")
    asked["messages"] += [
        {"role": "assistant", "text": "Prepared.", "changes": [proposal]},
        {"role": "user", "text": "Thanks"},
    ]
    events(api.post("/assistant/ask", asked))
    assert f"[Changes proposed: id {proposal}, now open]" in fake.seen["turns"][1].text


def test_the_web_is_searched_only_where_an_admin_allows_it(
    api: Any,
    library: Library,
    stocked: dict[str, Item],
    assistant: Callable[[Script], FakeAssistant],
) -> None:
    review = WebPage("https://games.example/review", "A review")
    other = WebPage("https://games.example/other", "Something else")

    def script(tool: Callable[[str, dict[str, Any]], ToolOutcome]) -> dict[str, Any]:
        tool("web_search", {"query": "add-on contents"})
        # A page the search found, twice, and an address of the model's own making.
        named = [review.url, "https://made-up.example/", review.url, 7]
        return {"text": "It holds two more worlds.", "games": [], "sources": named}

    fake = assistant(script)
    fake.pages = (other, review)
    integrations.save("claude", enabled=True, secrets={"api_key": "sk-test"})
    plain = last(api.post("/assistant/ask", question(library)))
    assert fake.seen["web_searches"] == 0
    assert "sources" not in fake.seen["schema"]["properties"]
    assert "search the web" not in fake.seen["system"]
    assert plain["sources"] == []

    integrations.save("claude", options={"web_searches": 3})
    lines = events(api.post("/assistant/ask", question(library)))
    assert fake.seen["web_searches"] == 3
    assert fake.seen["schema"]["required"] == ["text", "games", "sources"]
    assert "search the web" in fake.seen["system"]
    # The library's tools are all it runs itself: the search is the service's.
    steps = [line["text"] for line in lines if line["type"] == "step"]
    assert len(steps) == 1
    assert "add-on contents" in steps[0]
    assert lines[-1]["sources"] == [{"url": review.url, "title": "A review"}]

    integrations.save("claude", options={"web_searches": 500})
    last(api.post("/assistant/ask", question(library)))
    assert fake.seen["web_searches"] == chat.MAX_WEB_SEARCHES
    assert chat._step(ChatStep("web_search", {})) != ""


def searched(call_id: str, query: str, results: Any) -> list[Any]:
    return [
        SimpleNamespace(
            type="server_tool_use", id=call_id, name="web_search", input={"query": query}
        ),
        SimpleNamespace(type="web_search_tool_result", tool_use_id=call_id, content=results),
    ]


def test_claude_searches_the_web_with_its_own_tool(db: None) -> None:
    def tool(name: str, arguments: dict[str, Any]) -> ToolOutcome:
        return ToolOutcome("nothing")

    def asked(client: FakeClaude, searches: int = 3) -> tuple[list[ChatStep], ChatAnswer]:
        exchange = source(client).answer(
            "Be brief.", [ChatTurn("user", "New?")], [], tool, {"type": "object"}, searches
        )
        steps = []
        while True:
            try:
                steps.append(next(exchange))
            except StopIteration as done:
                return steps, done.value

    found = [
        SimpleNamespace(type="web_search_result", url="https://a.example/x", title="A"),
        SimpleNamespace(type="web_search_result", url="javascript:alert(1)", title="B"),
    ]
    failed = SimpleNamespace(type="web_search_tool_result_error", error_code="unavailable")
    paused = said("pause_turn", *searched("s1", "new part", found), *searched("s2", "more", failed))
    again = [SimpleNamespace(type="web_search_result", url="https://a.example/x", title="A again")]
    client = FakeClaude(paused, said("end_turn", *searched("s3", "last", again), text("{}")))
    steps, answer = asked(client)
    assert steps == [
        ChatStep("web_search", {"query": "new part"}),
        ChatStep("web_search", {"query": "more"}),
    ]
    assert answer.pages == (WebPage("https://a.example/x", "A"),)
    web = {"type": "web_search_20250305", "name": "web_search", "max_uses": 3}
    assert [request["tools"] for request in client.requests] == [[web], [web]]
    # A paused turn goes back as it came, with nothing of ours after it.
    assert client.requests[1]["messages"][1:] == [{"role": "assistant", "content": paused.content}]

    # Where the service won't take the search, the question is answered without it …
    request = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
    refused = anthropic.BadRequestError(
        "web search is not enabled", response=httpx2.Response(400, request=request), body=None
    )
    client = FakeClaude(refused, said("end_turn", text("{}")))
    assert asked(client)[1].text == "{}"
    assert [request["tools"] for request in client.requests] == [[web], []]
    # … but not once a search is part of the exchange, nor when it wasn't the search.
    with pytest.raises(ProviderError):
        asked(FakeClaude(paused, refused))
    with pytest.raises(ProviderError):
        asked(FakeClaude(refused), searches=0)
