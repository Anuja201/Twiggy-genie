"""MCP client adapter for Genie: talks to the same remote /mcp endpoint as external clients.

The user's Bearer token is attached at the HTTP layer only; it is never given to the LLM and
never appears in tool arguments or logs.
"""
from __future__ import annotations

import copy
import json
import time
from contextlib import AsyncExitStack
from dataclasses import dataclass
from typing import Any

import httpx2
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

ALLOWED_TOOLS = frozenset({"search_restaurants", "get_menu", "add_to_cart", "remove_from_cart", "view_cart",
                           "preview_order", "place_order", "track_order", "cancel_order"})
_IDENTITY_KEYS = {"user_id", "userid", "user", "email", "token", "authorization"}
_TOOL_SCHEMA_CACHE_TTL_S = 300.0
_TOOL_SCHEMA_CACHE: dict[str, tuple[float, list[dict[str, Any]]]] = {}


@dataclass
class ToolOutcome:
    ok: bool
    data: dict[str, Any]          # structured result, or {"code","message","details"} on error
    raw_text: str = ""


class McpUnavailable(RuntimeError):
    pass


class McpToolClient:
    def __init__(self, url: str, token: str, timeout: float = 30.0) -> None:
        self._url, self._token, self._timeout = url, token, timeout
        self._stack = AsyncExitStack()
        self._client: Client | None = None
        self.tools: list[dict[str, Any]] = []
        self.tool_schema_cache_hit = False

    async def __aenter__(self) -> "McpToolClient":
        try:
            http = httpx2.AsyncClient(headers={"Authorization": f"Bearer {self._token}"}, timeout=self._timeout)
            await self._stack.enter_async_context(http)
            self._client = await self._stack.enter_async_context(Client(streamable_http_client(self._url, http_client=http)))
            cached = _TOOL_SCHEMA_CACHE.get(self._url)
            if cached is not None and time.monotonic() - cached[0] < _TOOL_SCHEMA_CACHE_TTL_S:
                self.tools = copy.deepcopy(cached[1])
                self.tool_schema_cache_hit = True
                return self
            listed = await self._client.list_tools()
        except Exception as exc:  # network, 401, protocol errors
            await self._stack.aclose()
            raise McpUnavailable(f"Cannot reach the ordering service: {exc}") from exc
        # Only the eight commerce tools are exposed to the model, with the server's own schemas.
        self.tools = [{"type": "function", "function": {"name": t.name, "description": t.description or "",
                                                        "parameters": t.input_schema}}
                    for t in listed.tools if t.name in ALLOWED_TOOLS]
        _TOOL_SCHEMA_CACHE[self._url] = (time.monotonic(), copy.deepcopy(self.tools))
        return self


    async def __aexit__(self, *exc: Any) -> None:
        await self._stack.aclose()

    async def call(self, name: str, arguments: dict[str, Any] | None) -> ToolOutcome:
        if name not in ALLOWED_TOOLS or self._client is None:
            return ToolOutcome(False, {"code": "UNKNOWN_TOOL", "message": f"Tool {name!r} is not available."})
        # Identity is derived from the Bearer token server-side; strip anything the model tries to inject.
        args = {k: v for k, v in (arguments or {}).items() if k.lower() not in _IDENTITY_KEYS}
        try:
            res = await self._client.call_tool(name, args)
        except Exception as exc:
            return ToolOutcome(False, {"code": "MCP_ERROR", "message": str(exc)[:300]})
        text = "".join(getattr(c, "text", "") for c in (res.content or []))
        if res.is_error:
            return ToolOutcome(False, _parse_error(text), text)
        return ToolOutcome(True, res.structured_content or _try_json(text), text)


def _try_json(text: str) -> dict[str, Any]:
    try:
        value = json.loads(text)
        return value if isinstance(value, dict) else {"result": value}
    except ValueError:
        return {"text": text}


def _parse_error(text: str) -> dict[str, Any]:
    start = text.find("{")
    if start >= 0:
        try:
            obj = json.loads(text[start:])
            if isinstance(obj, dict) and "code" in obj:
                return obj
        except ValueError:
            pass
    return {"code": "TOOL_ERROR", "message": text[:300] or "Tool call failed"}
