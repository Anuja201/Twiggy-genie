"""MCP transport/auth/schema tests against a REAL uvicorn server using the official MCP client.

Uses an in-memory stub backend so these tests need no database. They verify what the MCP layer
itself owns: the commerce tools, typed schemas, Streamable HTTP at /mcp, Bearer auth on every
request, per-user identity from the token, and structured error mapping.
"""
import asyncio
import json
import socket
import threading
import time

import httpx2
import pytest
import uvicorn
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

from app.core.errors import DomainError, unauthorized
from app.mcp.server import TOOL_NAMES, build_mcp_app

TOKENS = {"tok-alice": "alice", "tok-bob": "bob"}


class StubBackend:
    """Implements the ToolBackend protocol with per-user in-memory state."""

    def __init__(self):
        self.carts: dict[str, dict[str, int]] = {}
        self.calls: list[tuple[str, str]] = []

    def authenticate(self, authorization):
        if not authorization or not authorization.startswith("Bearer "):
            raise unauthorized("Missing or malformed Authorization header")
        user = TOKENS.get(authorization.split(" ", 1)[1])
        if not user:
            raise unauthorized("Invalid token")
        return user

    def _cart(self, user, **extra):
        items = [{"dish_id": d, "name": d, "quantity": q, "unit_price": 100.0, "line_total": 100.0 * q}
                 for d, q in self.carts.get(user, {}).items()]
        total = sum(i["line_total"] for i in items)
        return {"cart_id": f"cart-{user}", "restaurant": None, "items": items, "subtotal": total, "charges": [],
                "total": total, "budget": {"limit": None, "remaining": None, "within_budget": True},
                "requires_high_value_ack": False, "high_value_threshold": 2000.0, "eta_minutes": 30,
                "eta_note": "estimate", "issues": [], "version": 1}

    def search_restaurants(self, authorization, **kw):
        user = self.authenticate(authorization)
        self.calls.append(("search", user))
        return {"restaurants": [{"id": "R001", "name": "Chaat Hub 1", "user": user, "args": {k: v for k, v in kw.items() if v is not None}}],
                "total_matches": 1, "notes": [], "applied": {}}

    def get_menu(self, authorization, restaurant_id):
        self.authenticate(authorization)
        if restaurant_id == "R999":
            raise DomainError("RESTAURANT_NOT_FOUND", "Restaurant not found", 404)
        return {"restaurant": {"id": restaurant_id}, "dishes": [], "hidden_unsafe_count": 0}

    def add_to_cart(self, authorization, dish_id, quantity=1, budget=None):
        user = self.authenticate(authorization)
        if dish_id == "D0666":
            raise DomainError("ALLERGEN_PRESENT", "contains peanut", 422, {"dish_id": dish_id})
        self.carts.setdefault(user, {})[dish_id] = self.carts.get(user, {}).get(dish_id, 0) + quantity
        return {"added": {"dish_id": dish_id, "name": dish_id, "quantity_in_cart": self.carts[user][dish_id]}, "cart": self._cart(user)}

    def remove_from_cart(self, authorization, dish_id):
        user = self.authenticate(authorization)
        self.carts.setdefault(user, {}).pop(dish_id, None)
        return self._cart(user)

    def view_cart(self, authorization, budget=None):
        return self._cart(self.authenticate(authorization))

    def preview_order(self, authorization, budget=None):
        user = self.authenticate(authorization)
        return {"confirmation_id": f"cnf_{user}", "expires_at": "2030-01-01T00:00:00+00:00", "expires_in_seconds": 300,
                "restaurant": {}, "items": [], "subtotal": 0.0, "charges": [], "total": 0.0, "delivery_address": {},
                "eta_minutes": 30, "eta_note": "estimate", "requires_high_value_ack": False, "high_value_threshold": 2000.0,
                "next_step": "confirm"}

    def _order(self, user):
        return {"id": f"order-{user}", "status": "PLACED", "restaurant": {}, "items": [], "subtotal": 0.0, "charges": [],
                "total": 0.0, "eta_minutes": 30, "eta_note": "estimate", "estimated_delivery_at": None, "placed_at": None,
                "delivery_address": {}, "history": [], "can_cancel": True, "cancellation_policy": "p"}

    def place_order(self, authorization, confirmation_id, high_value_ack=False):
        user = self.authenticate(authorization)
        if confirmation_id != f"cnf_{user}":  # someone else's id looks identical to an invalid one
            raise DomainError("CONFIRMATION_INVALID", "Unknown or invalid confirmation_id.", 422)
        return self._order(user)

    def track_order(self, authorization, order_id=None):
        return self._order(self.authenticate(authorization))

    def cancel_order(self, authorization, order_id=None, reason=None):
        return {"cancelled": True, "order": self._order(self.authenticate(authorization))}


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def server():
    backend = StubBackend()
    app = build_mcp_app(backend, auth_required=True)
    port = _free_port()
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning", lifespan="on")
    srv = uvicorn.Server(config)
    thread = threading.Thread(target=srv.run, daemon=True)
    thread.start()
    for _ in range(100):
        if srv.started:
            break
        time.sleep(0.05)
    assert srv.started, "uvicorn did not start"
    yield f"http://127.0.0.1:{port}/mcp", backend
    srv.should_exit = True
    thread.join(timeout=5)


def run(coro):
    return asyncio.run(coro)


def client_for(url: str, token: str | None):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    http = httpx2.AsyncClient(headers=headers, timeout=30)
    return Client(streamable_http_client(url, http_client=http))


def test_commerce_tools_with_typed_schemas(server):
    url, _ = server

    async def go():
        async with client_for(url, "tok-alice") as c:
            return (await c.list_tools()).tools

    tools = run(go())
    assert sorted(t.name for t in tools) == sorted(TOOL_NAMES) and len(TOOL_NAMES) == 9
    by = {t.name: t for t in tools}
    for t in tools:
        assert t.description and len(t.description) > 40, t.name
        assert t.input_schema["type"] == "object"
        assert t.output_schema and t.output_schema["type"] == "object", f"{t.name} lacks an output schema"
    assert by["place_order"].input_schema["required"] == ["confirmation_id"]
    assert "diet" in by["search_restaurants"].input_schema["properties"]
    # No tool accepts a user identity argument.
    for t in tools:
        assert not {"user_id", "userId", "user"} & set(t.input_schema.get("properties", {})), t.name


def test_missing_and_invalid_bearer_rejected_with_401(server):
    url, _ = server

    async def go(headers):
        async with httpx2.AsyncClient(headers=headers) as http:
            return await http.post(url, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
                                   headers={"Accept": "application/json, text/event-stream"})

    for headers in ({}, {"Authorization": "Bearer nope"}, {"Authorization": "Basic abc"}, {"Authorization": "Bearer"}):
        r = run(go(headers))
        assert r.status_code == 401, headers
        assert "Bearer" in r.headers.get("www-authenticate", "")
        assert r.json()["error"]["code"] == "UNAUTHORIZED"


def test_tool_call_returns_structured_output_for_the_token_owner(server):
    url, backend = server

    async def go():
        async with client_for(url, "tok-alice") as a, client_for(url, "tok-bob") as b:
            ra = await a.call_tool("search_restaurants", {"city": "Pune", "min_spice": 3})
            rb = await b.call_tool("search_restaurants", {})
            return ra, rb

    ra, rb = run(go())
    assert not ra.is_error
    assert ra.structured_content["restaurants"][0]["user"] == "alice"
    assert ra.structured_content["restaurants"][0]["args"] == {"city": "Pune", "min_spice": 3, "limit": 10, "jain_only": False}
    assert rb.structured_content["restaurants"][0]["user"] == "bob"


def test_carts_are_isolated_between_tokens(server):
    url, _ = server

    async def go():
        async with client_for(url, "tok-alice") as a, client_for(url, "tok-bob") as b:
            await a.call_tool("add_to_cart", {"dish_id": "D0001", "quantity": 2})
            return (await a.call_tool("view_cart", {})).structured_content, (await b.call_tool("view_cart", {})).structured_content

    alice, bob = run(go())
    assert [i["dish_id"] for i in alice["items"]] == ["D0001"] and alice["items"][0]["quantity"] == 2
    assert all(i["dish_id"] != "D0001" for i in bob["items"]) or bob["items"] == []


def test_remove_from_cart_is_authenticated_and_isolated_by_user(server):
    url, _ = server

    async def go():
        async with client_for(url, "tok-alice") as alice, client_for(url, "tok-bob") as bob:
            await alice.call_tool("add_to_cart", {"dish_id": "D0001", "quantity": 1})
            await bob.call_tool("add_to_cart", {"dish_id": "D0001", "quantity": 2})
            removed = await alice.call_tool("remove_from_cart", {"dish_id": "D0001"})
            alice_cart = await alice.call_tool("view_cart", {})
            bob_cart = await bob.call_tool("view_cart", {})
            return removed.structured_content, alice_cart.structured_content, bob_cart.structured_content

    removed, alice_cart, bob_cart = run(go())
    assert removed["items"] == []
    assert alice_cart["items"] == []
    assert bob_cart["items"][0]["quantity"] == 2


def test_domain_errors_become_structured_tool_errors(server):
    url, _ = server

    async def go():
        async with client_for(url, "tok-alice") as a:
            return await a.call_tool("add_to_cart", {"dish_id": "D0666", "quantity": 1})

    res = run(go())
    assert res.is_error
    text = res.content[0].text
    payload = json.loads(text[text.index("{"):])
    assert payload["code"] == "ALLERGEN_PRESENT" and payload["details"]["dish_id"] == "D0666"


def test_invalid_input_is_rejected_before_the_backend(server):
    url, backend = server
    before = len(backend.calls)

    async def go():
        async with client_for(url, "tok-alice") as a:
            return [await a.call_tool("get_menu", {"restaurant_id": "not-an-id"}),
                    await a.call_tool("add_to_cart", {"dish_id": "D0001", "quantity": 0}),
                    await a.call_tool("search_restaurants", {"city": "Atlantis"}),
                    await a.call_tool("place_order", {})]

    results = run(go())
    assert all(r.is_error for r in results)
    assert len(backend.calls) == before


def test_confirmation_of_another_user_is_not_usable(server):
    url, _ = server

    async def go():
        async with client_for(url, "tok-alice") as a, client_for(url, "tok-bob") as b:
            preview = (await a.call_tool("preview_order", {})).structured_content
            stolen = await b.call_tool("place_order", {"confirmation_id": preview["confirmation_id"]})
            own = await a.call_tool("place_order", {"confirmation_id": preview["confirmation_id"]})
            return stolen, own

    stolen, own = run(go())
    assert stolen.is_error and "CONFIRMATION_INVALID" in stolen.content[0].text
    assert not own.is_error and own.structured_content["status"] == "PLACED"
