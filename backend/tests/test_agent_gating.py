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

from app.agents.genie import (GenieAgent, _provider_history, broad_food_search_args,
                              build_system_prompt, is_affirmative, pending_from_history)
from app.agents.mcp_client import McpToolClient, ToolOutcome
from app.agents.openai_llm import LLMUnavailable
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


class UnavailableLLM:
    async def stream(self, messages, tools):
        raise LLMUnavailable("both configured providers failed")
        yield  # Make this an async generator for the agent interface.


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
            "search_restaurants": {"restaurants": [{
                "id": "R001", "name": "Test Kitchen", "city": "Pune", "cuisine": "Indian", "rating": 4.5,
                "matching_dishes": [
                    {"id": "D0001", "name": "Chili Bowl", "price": 230.0}
                ]}], "total_matches": 1},
            "get_menu": {"restaurant": {"id": args.get("restaurant_id"), "name": "Test Kitchen"},
                         "dishes": [{"id": "D0001", "name": "Chili Bowl", "price": 230.0}]},
            "add_to_cart": {"added": {"name": "Paneer", "quantity_in_cart": 1}, "cart": {"total": 100}},
            "preview_order": {"confirmation_id": "cnf_test", "total": 100, "requires_high_value_ack": False},
        }.get(name, {})
        return ToolOutcome(True, data)


class ConcurrencyMCP(RecordingMCP):
    def __init__(self):
        super().__init__()
        self.active = 0
        self.max_active = 0

    async def call(self, name, args):
        self.calls.append((name, dict(args)))
        self.active += 1
        self.max_active = max(self.max_active, self.active)
        await asyncio.sleep(0.02)
        self.active -= 1
        return ToolOutcome(True, {})


class MissingCityMCP(RecordingMCP):
    async def call(self, name, args):
        self.calls.append((name, dict(args)))
        return ToolOutcome(False, {"code": "VALIDATION_ERROR", "message": "city is required"})


def run_agent(llm, mcp, history=None, message="find food", profile=None):
    async def go():
        agent = GenieAgent(llm, mcp, profile or {"diet": "veg", "allergens": [], "city": "Pune", "default_budget": None})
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
    events, _ = run_agent(llm, mcp, message="Find some options")
    assert [name for name, _ in mcp.calls] == ["search_restaurants"]
    result_ids = [e["data"]["id"] for e in events if e["event"] == "tool_result"]
    assert result_ids == ["s1", "s2"]
    assistant_calls = [m for m in llm.seen_messages[0] if m["role"] == "assistant" and m.get("tool_calls")][-1]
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
    run_agent(llm, mcp, message="Compare South Indian restaurants in Pune and Mumbai")
    assert len(mcp.calls) == 2
    assert mcp.calls[0][1]["city"] == "Pune" and mcp.calls[1][1]["city"] == "Mumbai"


def test_semantically_equivalent_searches_are_reused_within_turn():
    llm = ScriptedLLM([
        [{"type": "tool_calls", "calls": [
            tool_call("search_restaurants", {"keywords": "Paneer, Tikka", "cuisine": "North Indian"}, "s1"),
            tool_call("search_restaurants", {
                "city": "Pune", "keywords": "tikka paneer", "cuisine": "north indian",
                "limit": 10, "jain_only": False,
            }, "s2"),
        ]}],
        [{"type": "token", "text": "Done."}],
    ])
    mcp = RecordingMCP()
    run_agent(llm, mcp, message="Find paneer tikka")
    assert len(mcp.calls) == 1


def test_mcp_schema_cache_reuse_keeps_per_call_user_authentication(mcp_url):
    async def go():
        async with McpToolClient(mcp_url, "tok-alice") as first:
            first.tools[0]["function"]["name"] = "local mutation"
        async with McpToolClient(mcp_url, "tok-bob") as second:
            assert second.tool_schema_cache_hit
            assert second.tools[0]["function"]["name"] != "local mutation"
            return await second.call("view_cart", {})
    outcome = asyncio.run(go())
    assert outcome.ok and outcome.data["cart_id"] == "cart-bob"


def test_independent_read_only_tools_run_concurrently():
    llm = ScriptedLLM([
        [{"type": "tool_calls", "calls": [
            tool_call("search_restaurants", {"city": "Pune"}, "s1"),
            tool_call("get_menu", {"restaurant_id": "R001"}, "m1"),
        ]}],
        [{"type": "token", "text": "Done."}],
    ])
    mcp = ConcurrencyMCP()
    run_agent(llm, mcp)
    assert mcp.max_active == 2


def test_cart_mutation_remains_sequential_with_read_only_tools():
    llm = ScriptedLLM([
        [{"type": "tool_calls", "calls": [
            tool_call("view_cart", {}, "v1"),
            tool_call("add_to_cart", {"dish_id": "D0001", "quantity": 1}, "a1"),
        ]}],
        [{"type": "token", "text": "Done."}],
    ])
    mcp = ConcurrencyMCP()
    run_agent(llm, mcp)
    assert mcp.max_active == 1


def test_recent_context_window_keeps_explicit_budget_message():
    history = [{"role": "user", "content": "Keep my order under ₹350."}]
    history.extend({"role": "assistant", "content": f"Older reply {i}."} for i in range(30))
    selected = GenieAgent._model_history(history, None)
    assert len(selected) == 17
    assert selected[0]["content"] == "Keep my order under ₹350."
    assert selected[-1]["content"] == "Older reply 29."


@pytest.mark.parametrize(("message", "expected_filters"), [
    ("show me a spicy food", {"limit": 5, "city": "Pune", "min_spice": 3}),
    ("suggest something tasty", {"limit": 5, "city": "Pune"}),
    ("I want something delicious", {"limit": 5, "city": "Pune"}),
])
def test_broad_food_requests_search_before_answer_without_inventing_preferences(message, expected_filters):
    llm = ScriptedLLM([[{"type": "token", "text": "Here are some available options."}]])
    mcp = RecordingMCP()
    profile = {"diet": None, "allergens": [], "city": "Pune", "default_budget": None}
    events, _ = run_agent(llm, mcp, message=message, profile=profile)

    assert [name for name, _ in mcp.calls] == ["search_restaurants"]
    search_args = mcp.calls[0][1]
    assert search_args == expected_filters
    assert not {"diet", "allergens", "budget"} & set(search_args)
    assert [event["event"] for event in events[:2]] == ["tool_call", "tool_result"]
    result = next(event["data"]["data"] for event in events if event["event"] == "tool_result")
    dish = result["restaurants"][0]["matching_dishes"][0]
    assert result["restaurants"][0]["name"] == "Test Kitchen"
    assert dish["name"] == "Chili Bowl" and dish["price"] == 230.0
    assert len(llm.seen_messages) == 0


def test_vegetarian_dinner_request_uses_canonical_diet_without_unsupported_meal_filter():
    args = broad_food_search_args(
        "Show vegetarian dinner options.",
        {"diet": "nonveg", "allergens": [], "city": "Pune", "default_budget": None},
    )
    assert args == {"limit": 5, "city": "Pune", "diet": "veg"}
    assert "meal_type" not in args


def test_provider_history_replays_tool_calls_with_matching_tool_results():
    history = [
        {"role": "user", "content": "Find restaurants"},
        {"role": "assistant", "content": "Here are options.", "tool_calls": [{
            "id": "s1", "name": "search_restaurants", "arguments": {"city": "Pune", "limit": 5},
            "result": {"restaurants": [{"id": "R001", "name": "Test Kitchen"}]},
        }]},
    ]
    messages = _provider_history(history)
    assert [message["role"] for message in messages] == ["user", "assistant", "tool", "assistant"]
    assert messages[1]["tool_calls"][0]["function"]["name"] == "search_restaurants"
    assert messages[2]["tool_call_id"] == "s1" and "Test Kitchen" in messages[2]["content"]


@pytest.mark.parametrize(("message", "expected_filters"), [
    ("Show me a spicy food.", {"limit": 5, "city": "Pune", "min_spice": 3}),
    ("Suggest popular dishes near me.", {"limit": 5, "city": "Pune"}),
])
def test_requested_food_queries_search_and_return_actual_results_when_both_llms_fail(message, expected_filters):
    mcp = RecordingMCP()
    profile = {"diet": None, "allergens": [], "city": "Pune", "default_budget": None}
    events, agent = run_agent(UnavailableLLM(), mcp, message=message, profile=profile)

    assert mcp.calls == [("search_restaurants", expected_filters)]
    assert events[0]["event"] == "tool_call" and events[0]["data"]["name"] == "search_restaurants"
    assert events[1]["event"] == "tool_result" and events[1]["data"]["name"] == "search_restaurants"
    response = "".join(event["data"]["text"] for event in events if event["event"] == "token")
    assert "Chili Bowl" in response and "Test Kitchen" in response and "₹230.0" in response
    assert agent.stats.rounds == 0


def test_restaurant_recommendations_search_real_mcp_rows_and_keep_activity_name_when_llm_is_down():
    mcp = RecordingMCP()
    profile = {"diet": None, "allergens": [], "city": "Pune", "default_budget": None}
    events, _ = run_agent(UnavailableLLM(), mcp, message="Recommend restaurants near me", profile=profile)
    assert mcp.calls == [("search_restaurants", {"limit": 5, "city": "Pune"})]
    assert events[0]["data"]["name"] == "search_restaurants"
    answer = "".join(event["data"]["text"] for event in events if event["event"] == "token")
    assert "Test Kitchen" in answer and "Pune" in answer and "Chili Bowl" not in answer


def test_missing_saved_location_prompts_for_city_after_search_requires_it():
    mcp = MissingCityMCP()
    profile = {"diet": None, "allergens": [], "city": None, "default_budget": None}
    events, _ = run_agent(UnavailableLLM(), mcp, message="Recommend restaurants near me", profile=profile)
    answer = "".join(event["data"]["text"] for event in events if event["event"] == "token")
    assert "Which city should I search?" in answer


def test_menu_follow_up_uses_saved_search_result_and_real_restaurant_id():
    llm = UnavailableLLM()
    mcp = RecordingMCP()
    history = [
        {"role": "user", "content": "Find restaurants"},
        {"role": "assistant", "content": "Here are two." , "tool_calls": [{
            "id": "s1", "name": "search_restaurants", "ok": True, "summary": "Found restaurants",
            "data": {"restaurants": [
                {"id": "R010", "name": "One", "matching_dishes": []},
                {"id": "R020", "name": "Test Kitchen", "matching_dishes": []},
            ]},
        }]},
        {"role": "user", "content": "I want the second restaurant."},
    ]
    events, _ = run_agent(llm, mcp, history=history, message="Show me its menu")
    assert mcp.calls == [("get_menu", {"restaurant_id": "R020"})]
    assert next(event for event in events if event["event"] == "tool_call")["data"]["name"] == "get_menu"
    answer = "".join(event["data"]["text"] for event in events if event["event"] == "token")
    assert "Chili Bowl" in answer and "₹230.0" in answer


def test_prior_catalog_results_are_supplied_to_follow_up_turn():
    llm = ScriptedLLM([[{"type": "token", "text": "I'll use the selected restaurant."}]])
    history = [{"role": "assistant", "content": "Here are restaurants.", "tool_calls": [{
        "id": "s1", "name": "search_restaurants", "ok": True,
        "data": {"restaurants": [{"id": "R001", "name": "Test Kitchen"}]},
    }]}]
    run_agent(llm, RecordingMCP(), history=history, message="Show me its menu")
    assert any("Test Kitchen" in str(message.get("content")) and message["role"] == "system"
               for message in llm.seen_messages[0])


def test_model_invented_diet_budget_rating_and_city_do_not_trigger_a_second_search():
    llm = ScriptedLLM([
        [{"type": "tool_calls", "calls": [tool_call("search_restaurants", {
            "diet": "veg", "allergens": ["peanut"], "budget": 400,
            "min_rating": 4, "city": "Mumbai",
        }, "invented-search")] }],
        [{"type": "token", "text": "Here are available options."}],
    ])
    mcp = RecordingMCP()
    profile = {"diet": None, "allergens": [], "city": "Pune", "default_budget": None}
    _, agent = run_agent(llm, mcp, message="Find paneer tikka", profile=profile)
    assert len(llm.seen_messages) == 2
    assert len(mcp.calls) == 1
    assert mcp.calls[0][1] == {"keywords": "paneer tikka"}
    assert agent.stats.cached_search_hits == 1


def test_explicit_budget_is_preserved_without_accepting_model_budget_amount():
    llm = ScriptedLLM([
        [{"type": "tool_calls", "calls": [tool_call("search_restaurants", {
            "budget": 400, "min_spice": 3,
        }, "budget-search")] }],
        [{"type": "token", "text": "Here are available options."}],
    ])
    mcp = RecordingMCP()
    profile = {"diet": None, "allergens": [], "city": "Pune", "default_budget": None}
    run_agent(llm, mcp, message="find spicy food under ₹300", profile=profile)
    assert mcp.calls == [("search_restaurants", {"budget": 300.0, "min_spice": 3})]


def test_explicit_allergen_preference_is_preserved():
    llm = ScriptedLLM([
        [{"type": "tool_calls", "calls": [tool_call("search_restaurants", {
            "allergens": ["peanut", "gluten"],
        }, "allergen-search")] }],
        [{"type": "token", "text": "Here are available options."}],
    ])
    mcp = RecordingMCP()
    profile = {"diet": None, "allergens": [], "city": "Pune", "default_budget": None}
    run_agent(llm, mcp, message="suggest something tasty without peanuts", profile=profile)
    assert mcp.calls == [("search_restaurants", {"allergens": ["peanut"]})]


def test_profile_budget_and_diet_are_not_replaced_with_defaults_in_prompt():
    prompt = build_system_prompt({"diet": None, "allergens": [], "city": "Pune", "default_budget": None})
    assert "diet=None" in prompt and "default budget=none" in prompt
    assert "invent a numeric budget" in prompt
    assert "Do not assume vegetarian" in prompt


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


def test_all_commerce_tools_exposed_to_model(mcp_url):
    async def go():
        async with McpToolClient(mcp_url, "tok-alice") as mcp:
            return sorted(t["function"]["name"] for t in mcp.tools)
    assert len(asyncio.run(go())) == 9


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
