"""The MCP server: JSON-RPC messages in, answers out – without HTTP, so it can be tested
and read on its own (`api/mcp.py` is the endpoint around it).

Tools only, nothing kept between requests. Two generations of clients are answered on the
one endpoint, told apart by how they open: revision 2026-07-28 sends its version with
every request and may ask `server/discover`; older ones shake hands with `initialize`
(https://modelcontextprotocol.io/specification).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from django.utils.translation import ngettext

from config.version import VERSION

from .tools import TOOLS, Context, ToolError, call

MODERN = "2026-07-28"
LEGACY = ("2025-11-25", "2025-06-18", "2025-03-26")
VERSION_KEY = "io.modelcontextprotocol/protocolVersion"

PARSE_ERROR, INVALID_REQUEST, METHOD_NOT_FOUND, INVALID_PARAMS = -32700, -32600, -32601, -32602
HEADER_MISMATCH, UNSUPPORTED_VERSION = -32020, -32022

INSTRUCTIONS = (
    "shelvd is a person's video game collection. These tools read it: the games they own, "
    "on which platforms, how long each takes, how it was rated and how far the person is "
    "with it; also their wishlist, what they have played, and what they keep on lists of "
    "their own. Recommend only games the tools returned, say so when one is not in the collection "
    "(in_collection), and say which library you looked in "
    "when there are several. propose_changes prepares changes the person asked for: nothing is "
    "changed until they open review_at, check it and apply it, so give them that link and "
    "never say it is done. Only the person's wishlist is changed at once, by add_to_wishlist "
    "and update_wishlist: use them when the person asks for it. "
    "Ask them whenever a tool says something is unclear."
)


@dataclass(frozen=True)
class Reply:
    status: int
    body: dict[str, Any] | None = None  # None: nothing to say (a notification)


class RpcError(Exception):
    def __init__(self, code: int, message: str, status: int = 400, data: Any = None) -> None:
        super().__init__(message)
        self.code, self.message, self.status, self.data = code, message, status, data


def error(request_id: Any, exc: RpcError) -> Reply:
    body: dict[str, Any] = {"code": exc.code, "message": exc.message}
    if exc.data is not None:
        body["data"] = exc.data
    return Reply(exc.status, {"jsonrpc": "2.0", "id": request_id, "error": body})


def _modern_version(message: dict[str, Any], headers: dict[str, str]) -> str | None:
    """The version a 2026-07-28 client sends with every request; None for older clients."""
    params = message.get("params")
    meta = params.get("_meta") if isinstance(params, dict) else None
    stated = meta.get(VERSION_KEY) if isinstance(meta, dict) else None
    header = headers.get("mcp-protocol-version")
    if stated is None:
        return MODERN if header == MODERN else None
    if header is not None and header != stated:
        raise RpcError(HEADER_MISMATCH, "Header mismatch: MCP-Protocol-Version")
    if stated != MODERN:
        raise RpcError(
            UNSUPPORTED_VERSION,
            "Unsupported protocol version",
            data={"supported": [MODERN, *LEGACY], "requested": stated},
        )
    return MODERN


def _check_headers(message: dict[str, Any], headers: dict[str, str]) -> None:
    """Where a client names method and tool in headers too, they must say the same."""
    method = headers.get("mcp-method")
    if method is not None and method != message.get("method"):
        raise RpcError(HEADER_MISMATCH, "Header mismatch: Mcp-Method")
    name = headers.get("mcp-name")
    params = message.get("params")
    if name is not None and isinstance(params, dict) and name != params.get("name"):
        raise RpcError(HEADER_MISMATCH, "Header mismatch: Mcp-Name")


def _initialize(params: dict[str, Any]) -> dict[str, Any]:
    asked = params.get("protocolVersion")
    return {
        "protocolVersion": asked if asked in LEGACY else LEGACY[0],
        "capabilities": {"tools": {}},
        "serverInfo": {"name": "shelvd", "title": "shelvd", "version": VERSION},
        "instructions": INSTRUCTIONS,
    }


def _discover() -> dict[str, Any]:
    return {
        "supportedVersions": [MODERN, *LEGACY],
        "capabilities": {"tools": {}},
        "instructions": INSTRUCTIONS,
        "_meta": {"io.modelcontextprotocol/serverInfo": {"name": "shelvd", "version": VERSION}},
    }


def tool_list() -> list[dict[str, Any]]:
    return [
        {
            "name": tool.name,
            "title": tool.title,
            "description": tool.description,
            "inputSchema": tool.input.model_json_schema(),
            "annotations": {
                "readOnlyHint": tool.read_only,
                "destructiveHint": tool.destructive,
                "openWorldHint": False,
            },
        }
        for tool in TOOLS.values()
    ]


def call_tool(ctx: Context, params: dict[str, Any]) -> dict[str, Any]:
    name = str(params.get("name"))
    if name not in TOOLS:
        raise RpcError(INVALID_PARAMS, f"Unknown tool: {params.get('name')}")
    try:
        result = call(ctx, name, params.get("arguments") or {})
    except ToolError as exc:
        return _failed(str(exc))
    text = json.dumps(result, ensure_ascii=False)
    return {"content": [{"type": "text", "text": text}], "structuredContent": result}


def _failed(message: str) -> dict[str, Any]:
    # A result, not a protocol error: the model reads it and tries again.
    return {"content": [{"type": "text", "text": message}], "isError": True}


def _result(method: str, params: dict[str, Any], ctx: Context) -> dict[str, Any]:
    if method == "initialize":
        return _initialize(params)
    if method == "ping":
        return {}
    if method == "server/discover":
        return _discover()
    if method == "tools/list":
        return {"tools": tool_list()}
    if method == "tools/call":
        return call_tool(ctx, params)
    raise RpcError(METHOD_NOT_FOUND, f"Method not found: {method}", status=404)


def handle(message: Any, headers: dict[str, str], ctx: Context) -> Reply:
    """One JSON-RPC message (`headers`: lower-case names) → what to send back."""
    if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
        return error(None, RpcError(INVALID_REQUEST, "Expected one JSON-RPC 2.0 message"))
    request_id, method = message.get("id"), message.get("method")
    if not isinstance(method, str):
        # A response or something else we never asked for: taken, not answered.
        return Reply(202)
    if "id" not in message:
        return Reply(202)  # a notification (notifications/initialized …)
    params = message.get("params")
    try:
        modern = _modern_version(message, headers) is not None and method != "initialize"
        _check_headers(message, headers)
    except RpcError as exc:
        return error(request_id, exc)
    try:
        result = _result(method, params if isinstance(params, dict) else {}, ctx)
    except RpcError as exc:
        # Older clients read an error from the answer's body, whatever its status.
        return error(request_id, exc if modern else RpcError(exc.code, exc.message, 200, exc.data))
    if modern:
        result = {"resultType": "complete", **result}
        if method in ("tools/list", "server/discover"):
            # What a token may read is its own: never shared between clients.
            result |= {"ttlMs": 300_000, "cacheScope": "private"}
    return Reply(200, {"jsonrpc": "2.0", "id": request_id, "result": result})


class SelfTest:
    """The integration's "Test" button: there is no outside service to reach, so it says
    what the endpoint offers."""

    def test(self) -> str:
        count = len(TOOLS)
        text = ngettext(
            "The endpoint offers %(count)d tool.", "The endpoint offers %(count)d tools.", count
        )
        return text % {"count": count}
