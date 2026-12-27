"""Provider failover tests use stub OpenAI-compatible clients; no API is called."""
import asyncio
import sys
from types import SimpleNamespace

import pytest

from app.agents.openai_llm import LLMUnavailable, OpenAILLM, _Provider, _default_client_factory
from app.core.config import Settings


class ProviderError(Exception):
    def __init__(self, status_code):
        self.status_code = status_code


def content_chunk(text):
    delta = SimpleNamespace(content=text, tool_calls=[])
    return SimpleNamespace(usage=None, choices=[SimpleNamespace(delta=delta)])


class Stream:
    def __init__(self, items):
        self.items = items

    def __aiter__(self):
        async def generate():
            for item in self.items:
                if isinstance(item, Exception):
                    raise item
                yield item
        return generate()


class FakeClient:
    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []
        self.chat = SimpleNamespace(completions=self)

    async def create(self, **kwargs):
        self.requests.append(kwargs)
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


def run_stream(llm, tools=None):
    async def go():
        return [event async for event in llm.stream([], tools or [])]
    return asyncio.run(go())


def test_groq_404_falls_back_once_to_gemini(monkeypatch):
    monkeypatch.setattr("app.agents.openai_llm.get_settings", lambda: SimpleNamespace(
        groq_api_key="groq-test", groq_model="groq-model",
        gemini_api_key="gemini-test", gemini_model="gemini-model",
    ))
    clients = {
        "groq": FakeClient([ProviderError(404)]),
        "gemini": FakeClient([Stream([content_chunk("Hello")])]),
    }
    llm = OpenAILLM(client_factory=lambda provider: clients[provider.name])
    events = run_stream(llm)
    assert events == [{"type": "token", "text": "Hello"}]
    assert llm.provider_name == "gemini"


def test_both_providers_unavailable_raises_after_one_attempt_each(monkeypatch):
    monkeypatch.setattr("app.agents.openai_llm.get_settings", lambda: SimpleNamespace(
        groq_api_key="groq-test", groq_model="groq-model",
        gemini_api_key="gemini-test", gemini_model="gemini-model",
    ))
    clients = {
        "groq": FakeClient([ProviderError(429)]),
        "gemini": FakeClient([ProviderError(503)]),
    }
    llm = OpenAILLM(client_factory=lambda provider: clients[provider.name])
    with pytest.raises(LLMUnavailable):
        run_stream(llm)
    assert len(clients["groq"].requests) == 1
    assert len(clients["gemini"].requests) == 1


def test_active_groq_can_fall_back_to_gemini_on_a_later_404(monkeypatch):
    monkeypatch.setattr("app.agents.openai_llm.get_settings", lambda: SimpleNamespace(
        groq_api_key="groq-test", groq_model="groq-model",
        gemini_api_key="gemini-test", gemini_model="gemini-model",
    ))
    clients = {
        "groq": FakeClient([Stream([content_chunk("First")]), ProviderError(404)]),
        "gemini": FakeClient([Stream([content_chunk("Fallback")])]),
    }
    llm = OpenAILLM(client_factory=lambda provider: clients[provider.name])
    assert run_stream(llm) == [{"type": "token", "text": "First"}]
    assert run_stream(llm) == [{"type": "token", "text": "Fallback"}]
    assert llm.provider_name == "gemini"


def test_sdk_retries_are_disabled(monkeypatch):
    captured = {}

    class FakeAsyncOpenAI:
        def __init__(self, **kwargs):
            captured.update(kwargs)

    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(AsyncOpenAI=FakeAsyncOpenAI))
    _default_client_factory(_Provider("groq", "secret-for-test", "model", "https://example.invalid"))
    assert captured["max_retries"] == 0
    assert captured["timeout"] == 25.0


def test_groq_503_after_streaming_starts_does_not_restart_on_gemini(monkeypatch):
    monkeypatch.setattr("app.agents.openai_llm.get_settings", lambda: SimpleNamespace(
        groq_api_key="groq-test", groq_model="groq-model",
        gemini_api_key="gemini-test", gemini_model="gemini-model",
    ))
    clients = {
        "groq": FakeClient([Stream([content_chunk("Partial"), ProviderError(503)])]),
        "gemini": FakeClient([Stream([content_chunk("Duplicate")])]),
    }
    llm = OpenAILLM(client_factory=lambda provider: clients[provider.name])
    with pytest.raises(LLMUnavailable):
        run_stream(llm)
    assert len(clients["gemini"].responses) == 1  # Gemini was never called.


def test_gemini_remains_default_when_groq_is_not_configured(monkeypatch):
    monkeypatch.setattr("app.agents.openai_llm.get_settings", lambda: SimpleNamespace(
        groq_api_key=None, groq_model="openai/gpt-oss-120b",
        gemini_api_key="gemini-test", gemini_model="gemini-model",
    ))
    providers = []
    llm = OpenAILLM(client_factory=lambda provider: providers.append(provider.name) or FakeClient([
        Stream([content_chunk("Gemini")])
    ]))
    run_stream(llm)
    assert providers == ["gemini"]


def test_gpt_oss_tool_call_stream_preserves_all_commerce_tool_names(monkeypatch):
    monkeypatch.setattr("app.agents.openai_llm.get_settings", lambda: SimpleNamespace(
        groq_api_key="groq-test", groq_model="openai/gpt-oss-120b",
        gemini_api_key=None, gemini_model="gemini-model",
    ))
    names = ["search_restaurants", "get_menu", "add_to_cart", "remove_from_cart", "view_cart",
             "preview_order", "place_order", "track_order", "cancel_order"]
    chunk_calls = [SimpleNamespace(index=i, id=f"call-{i}",
                                   function=SimpleNamespace(name=name, arguments="{}"),
                                   extra_content=None, model_extra=None)
                   for i, name in enumerate(names)]
    chunk = SimpleNamespace(usage=None, choices=[SimpleNamespace(delta=SimpleNamespace(content=None, tool_calls=chunk_calls))])
    client = FakeClient([Stream([chunk])])
    llm = OpenAILLM(client_factory=lambda _provider: client)
    tools = [{"type": "function", "function": {"name": name, "parameters": {"type": "object"}}} for name in names]
    events = run_stream(llm, tools)
    assert events == [{"type": "tool_calls", "calls": [
        {"id": f"call-{i}", "name": name, "arguments": "{}"} for i, name in enumerate(names)
    ]}]
    assert client.requests[0]["tools"] == tools


def test_groq_settings_are_optional_and_preserve_gemini_fallback():
    settings = Settings.from_env({
        "APP_ENV": "test",
        "GROQ_API_KEY": " groq-test ",
        "GEMINI_API_KEY": " gemini-test ",
    })
    assert settings.groq_api_key == "groq-test"
    assert settings.groq_model == "openai/gpt-oss-120b"
    assert settings.openai_api_key == "gemini-test"
    assert settings.gemini_api_key == "gemini-test"
