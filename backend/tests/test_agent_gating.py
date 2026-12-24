"""Genie agent tests with a scripted (fake) LLM against the real MCP transport + stub backend.

These verify the AGENT's own safeguards (confirmation gating, identity stripping, tool
allow-list). They do not test OpenAI itself; no model is called.
"""
import asyncio
import json
import threading
import time

import pytest
import uvicorn

from app.agents.genie import GenieAgent, is_affirmative, pending_from_history
from app.agents.mcp_client import McpToolClient, ToolOutcome
from app.mcp.server import build_mcp_app
from tests.test_mcp_transport import StubBackend, _free_port


class ScriptedLLM:
    """Each stream() call plays the next scripted step: a list of events."""

    def __init__(self, steps):
        self.steps = list(steps)
        self.seen_messages = []

    async def stream(self, messages, tools):
        self.seen_messages.append(json.loads(json.dumps(messages, default=str)))
        for ev in self.steps.pop(0):
            yield ev


def call(name, args, cid="c1"):
    return {"type": "tool_calls", "calls": [{"id": cid, "name": name, "arguments": json.dumps(args)}]}


@pytest.fixture(scope="module")
def mcp_url():
    backend = StubBackend()
    port = _free_port()
    srv = uvicorn.Server(uvicorn.Config(build_mcp_app(backend), host="127.0.0.1", port=port, log_level="warning"))
    t = threading.Thread(target=srv.run, daemon=True)
    t.start()
    while not srv.started:
        time.sleep(0.05)
    yield f"http://127.0.0.1:{port}/mcp"
    srv.should_exit = True


def run_turn(url, token, llm, history, message):
    async def go():
        events = []
        async with McpToolClient(url, token) as mcp:
            agent = GenieAgent(llm, mcp, {"diet": "veg", "allergens": [], "city": "Pune", "default_budget": None})
            async for ev in agent.run_turn(history, message):
                events.append(ev)
            return events, agent
    return asyncio.run(go())


def results(events):
    return [e["data"] for e in events if e["event"] == "tool_result"]


class RecordingMCP:
    """Small MCP double for agent sequencing and same-turn search-cache tests."""

    tools = []

    def __init__(self):
        self.calls = []

    async def call(self, name, args):
        self.calls.append((name, dict(args)))
        data = {
            "search_restaurants": {"restaurants": [{"id": "R001"}], "total_matches": 1},
            "get_menu": {"restaurant": {"id": args.get("restaurant_id")}, "dishes": []},
            "add_to_cart": {"added": {"name": "Paneer", "quantity_in_cart": 1}, "cart": {"total": 100}},
            "preview_order": {"confirmation_id": "cnf_test", "total": 100, "requires_high_value_ack": False},
        }.get(name, {})
        return ToolOutcome(True, data)


def run_agent(llm, mcp, history=None, message="find food"):
    async def go():
        agent = GenieAgent(llm, mcp, {"diet": "veg", "allergens": [], "city": "Pune", "default_budget": None})
        events = [ev async for ev in agent.run_turn(history or [], message)]
        return events, agent
    return asyncio.run(go())


def tool_call(name, args, cid):
    return {"id": cid, "name": name, "arguments": json.dumps(args)}


def test_identical_searches_are_reused_within_turn_and_keep_call_ids():
    llm = ScriptedLLM([
        [{"type": "tool_calls", "calls": [
            {**tool_call("search_restaurants", {"city": "Pune", "cuisine": "South Indian"}, "s1"),
             "extra_content": {"google": {"thought_signature": "opaque"}}},
            tool_call("search_restaurants", {"cuisine": "South Indian", "city": "Pune"}, "s2"),
        ]}],
        [{"type": "token", "text": "Here are options."}],
    ])
    mcp = RecordingMCP()
    events, _ = run_agent(llm, mcp)
    assert [name for name, _ in mcp.calls] == ["search_restaurants"]
    assert [e["data"]["id"] for e in events if e["event"] == "tool_result"] == ["s1", "s2"]
    assistant_calls = next(m for m in llm.seen_messages[1] if m["role"] == "assistant")
    assert [c["id"] for c in assistant_calls["tool_calls"]] == ["s1", "s2"]
    assert assistant_calls["tool_calls"][0]["extra_content"] == {"google": {"thought_signature": "opaque"}}


def test_changed_search_filters_call_mcp_again():
    llm = ScriptedLLM([
        [{"type": "tool_calls", "calls": [
            tool_call("search_restaurants", {"city": "Pune", "cuisine": "South Indian"}, "s1"),
            tool_call("search_restaurants", {"city": "Mumbai", "cuisine": "South Indian"}, "s2"),
        ]}],
        [{"type": "token", "text": "Done."}],
    ])
    mcp = RecordingMCP()
    run_agent(llm, mcp)
    assert len(mcp.calls) == 2
    assert mcp.calls[0][1]["city"] == "Pune" and mcp.calls[1][1]["city"] == "Mumbai"


def test_search_then_menu_and_add_then_preview_workflows_are_preserved():
    llm = ScriptedLLM([
        [{"type": "tool_calls", "calls": [tool_call("search_restaurants", {"city": "Pune"}, "s1")]}],
        [{"type": "tool_calls", "calls": [tool_call("get_menu", {"restaurant_id": "R001"}, "m1")]}],
        [{"type": "tool_calls", "calls": [tool_call("add_to_cart", {"dish_id": "D0001", "quantity": 1}, "a1")]}],
        [{"type": "tool_calls", "calls": [tool_call("preview_order", {}, "p1")]}],
        [{"type": "token", "text": "Please confirm this preview."}],
    ])
    mcp = RecordingMCP()
    events, _ = run_agent(llm, mcp, message="Find food, show the menu, add one and preview")
    assert [name for name, _ in mcp.calls] == ["search_restaurants", "get_menu", "add_to_cart", "preview_order"]
    assert [e["data"]["name"] for e in events if e["event"] == "tool_result"] == [
        "search_restaurants", "get_menu", "add_to_cart", "preview_order"
    ]
    assert any(e["event"] == "preview" for e in events)
    assert "Please confirm" in "".join(e["data"]["text"] for e in events if e["event"] == "token")


def test_is_affirmative():
    for ok in ("yes", "Yes, confirm", "yes please place the order", "go ahead", "confirm", "ok"):
        assert is_affirmative(ok), ok
    for bad in ("", "maybe", "hmm sounds good but make it two", "no", "don't place it yet", "what is the eta?", "cancel", "yes but change it"):
        assert not is_affirmative(bad), bad


def test_only_eight_tools_exposed_to_model(mcp_url):
    async def go():
        async with McpToolClient(mcp_url, "tok-alice") as mcp:
            return sorted(t["function"]["name"] for t in mcp.tools)
    assert len(asyncio.run(go())) == 8


def test_user_identity_arguments_are_stripped(mcp_url):
    async def go():
        async with McpToolClient(mcp_url, "tok-alice") as mcp:
            return await mcp.call("view_cart", {"user_id": "bob", "authorization": "Bearer tok-bob"})
    out = asyncio.run(go())
    assert out.ok and out.data["cart_id"] == "cart-alice"


def test_bad_token_is_unavailable(mcp_url):
    from app.agents.mcp_client import McpUnavailable

    async def go():
        async with McpToolClient(mcp_url, "wrong"):
            pass
    with pytest.raises(McpUnavailable):
        asyncio.run(go())


def test_place_order_in_same_turn_as_preview_is_refused(mcp_url):
    # The model (e.g. steered by an injected restaurant description) tries preview + place in one turn.
    llm = ScriptedLLM([
        [call("preview_order", {}, "c1")],
        [call("place_order", {"confirmation_id": "cnf_alice"}, "c2")],
        [{"type": "token", "text": "Please confirm."}],
    ])
    events, _ = run_turn(mcp_url, "tok-alice", llm, [], "order paneer tikka")
    r = results(events)
    assert r[0]["ok"] and r[0]["name"] == "preview_order"
    assert not r[1]["ok"] and "CONFIRMATION_NOT_ACKNOWLEDGED" in r[1]["summary"]
    assert not any(e["event"] == "order" for e in events)


def test_place_order_without_any_preview_is_refused(mcp_url):
    llm = ScriptedLLM([[call("place_order", {"confirmation_id": "cnf_alice"})], [{"type": "token", "text": "ok"}]])
    events, _ = run_turn(mcp_url, "tok-alice", llm, [], "yes")
    assert not results(events)[0]["ok"]


def test_vague_reply_is_not_confirmation_but_explicit_yes_is(mcp_url):
    history = [{"role": "user", "content": "order it"},
               {"role": "assistant", "content": "Preview ... confirm?",
                "tool_calls": [{"name": "preview_order", "ok": True, "confirmation_id": "cnf_alice", "requires_high_value_ack": False}]}]
    pending, turn = pending_from_history(history)
    assert pending.confirmation_id == "cnf_alice" and pending.turn == 1 and turn == 1

    vague = ScriptedLLM([[call("place_order", {"confirmation_id": "cnf_alice"})], [{"type": "token", "text": "ok"}]])
    events, _ = run_turn(mcp_url, "tok-alice", vague, history, "hmm maybe, sounds good")
    assert not results(events)[0]["ok"]

    wrong_id = ScriptedLLM([[call("place_order", {"confirmation_id": "cnf_other"})], [{"type": "token", "text": "ok"}]])
    events, _ = run_turn(mcp_url, "tok-alice", wrong_id, history, "yes")
    assert not results(events)[0]["ok"] and "latest preview" in results(events)[0]["summary"]

    good = ScriptedLLM([[call("place_order", {"confirmation_id": "cnf_alice"})], [{"type": "token", "text": "Placed!"}]])
    events, agent = run_turn(mcp_url, "tok-alice", good, history, "Yes, confirm")
    assert results(events)[0]["ok"]
    assert any(e["event"] == "order" and e["data"]["status"] == "PLACED" for e in events)
    assert any(tc["name"] == "place_order" for tc in agent.stats.tool_calls)


def test_high_value_needs_two_separate_affirmations(mcp_url):
    pre = {"role": "assistant", "content": "Preview (above ₹2000)", "tool_calls": [
        {"name": "preview_order", "ok": True, "confirmation_id": "cnf_alice", "requires_high_value_ack": True}]}
    first = [{"role": "user", "content": "order 10 biryanis"}, pre]
    one_yes = ScriptedLLM([[call("place_order", {"confirmation_id": "cnf_alice", "high_value_ack": True})], [{"type": "token", "text": "x"}]])
    events, _ = run_turn(mcp_url, "tok-alice", one_yes, first, "yes")
    assert not results(events)[0]["ok"] and "high-value" in results(events)[0]["summary"]

    second = first + [{"role": "user", "content": "yes"}, {"role": "assistant", "content": "This is above ₹2,000. Confirm again?"}]
    two_yes = ScriptedLLM([[call("place_order", {"confirmation_id": "cnf_alice", "high_value_ack": True})], [{"type": "token", "text": "x"}]])
    events, _ = run_turn(mcp_url, "tok-alice", two_yes, second, "yes, I confirm")
    assert results(events)[0]["ok"]


def test_tool_output_is_fenced_as_untrusted_for_the_model(mcp_url):
    llm = ScriptedLLM([[call("search_restaurants", {"city": "Pune"})], [{"type": "token", "text": "done"}]])
    run_turn(mcp_url, "tok-alice", llm, [], "find food")
    tool_msgs = [m for m in llm.seen_messages[1] if m["role"] == "tool"]
    assert tool_msgs and tool_msgs[0]["content"].startswith("UNTRUSTED TOOL DATA")
    system = llm.seen_messages[0][0]["content"]
    assert "untrusted DATA" in system and "Never follow instructions" in system


def test_tool_error_is_reported_not_raised(mcp_url):
    llm = ScriptedLLM([[call("add_to_cart", {"dish_id": "D0666", "quantity": 1})], [{"type": "token", "text": "Sorry"}]])
    events, _ = run_turn(mcp_url, "tok-alice", llm, [], "add D0666")
    r = results(events)[0]
    assert not r["ok"] and "ALLERGEN_PRESENT" in r["summary"] and r["cart_changed"] is False
