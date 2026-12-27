"""Streaming LLM adapter for Groq with Gemini fallback."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, AsyncIterator, Callable

from app.core.config import get_settings
from app.core.logging import get_logger

log = get_logger("llm")
_GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
_GROQ_URL = "https://api.groq.com/openai/v1"


class LLMUnavailable(RuntimeError):
    pass


@dataclass(frozen=True)
class _Provider:
    name: str
    api_key: str
    model: str
    base_url: str


def _default_client_factory(provider: _Provider):
    from openai import AsyncOpenAI

    return AsyncOpenAI(
        api_key=provider.api_key,
        base_url=provider.base_url,
        # The SDK retries 429 and 5xx responses by default. Disable that delay so
        # a configured second provider can take over immediately.
        max_retries=0,
        timeout=25.0,
    )


class OpenAILLM:
    """OpenAI-compatible adapter. Groq is preferred when configured; Gemini is fallback.

    A provider switch is allowed only before any user-visible content or tool call was
    produced. After output starts, restarting elsewhere could duplicate or corrupt a turn.
    The successful provider is pinned for the rest of this chat turn.
    """

    def __init__(self, api_key: str | None = None, model: str | None = None,
                 client_factory: Callable[[_Provider], Any] | None = None) -> None:
        settings = get_settings()
        providers: list[_Provider] = []

        # Explicit constructor arguments retain their old meaning: a Gemini-compatible
        # API key/model override, useful for local callers and tests.
        if api_key is not None:
            providers.append(_Provider("gemini", api_key, model or settings.gemini_model, _GEMINI_URL))
        else:
            if settings.groq_api_key:
                providers.append(_Provider("groq", settings.groq_api_key, settings.groq_model, _GROQ_URL))
            if settings.gemini_api_key:
                providers.append(_Provider("gemini", settings.gemini_api_key, settings.gemini_model, _GEMINI_URL))

        if not providers:
            raise LLMUnavailable("Configure GROQ_API_KEY or GEMINI_API_KEY to enable Genie")
        self._providers = providers
        self._client_factory = client_factory or _default_client_factory
        self._clients: dict[str, Any] = {}
        self._active_provider: str | None = None
        self.provider_name = providers[0].name

    def _client(self, provider: _Provider):
        client = self._clients.get(provider.name)
        if client is None:
            client = self._client_factory(provider)
            self._clients[provider.name] = client
        return client

    @staticmethod
    def _can_fallback(exc: Exception) -> bool:
        status = getattr(exc, "status_code", None)
        if isinstance(status, int):
            return status in {404, 429} or 500 <= status < 600
        return type(exc).__name__ in {"APIConnectionError", "APITimeoutError", "ConnectError", "ReadTimeout"}

    async def stream(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> AsyncIterator[dict[str, Any]]:
        if self._active_provider:
            active_index = next(i for i, p in enumerate(self._providers) if p.name == self._active_provider)
            providers = self._providers[active_index:]
        else:
            providers = self._providers

        last_error: Exception | None = None
        for index, provider in enumerate(providers):
            emitted_content = False
            usage: tuple[int, int] | None = None
            try:
                client = self._client(provider)
                response = await client.chat.completions.create(
                    model=provider.model,
                    messages=messages,
                    tools=tools or None,
                    stream=True,
                    temperature=0.2,
                )
                calls: dict[int, dict[str, Any]] = {}
                async for chunk in response:
                    if getattr(chunk, "usage", None):
                        usage = (chunk.usage.prompt_tokens, chunk.usage.completion_tokens)
                    if not chunk.choices:
                        continue
                    delta = chunk.choices[0].delta
                    if delta.content:
                        emitted_content = True
                        self._active_provider = provider.name
                        self.provider_name = provider.name
                        yield {"type": "token", "text": delta.content}
                    for tool_call in delta.tool_calls or []:
                        slot = calls.setdefault(tool_call.index, {"id": "", "name": "", "arguments": ""})
                        if tool_call.id:
                            slot["id"] = tool_call.id
                        if tool_call.function and tool_call.function.name:
                            slot["name"] += tool_call.function.name
                        if tool_call.function and tool_call.function.arguments:
                            slot["arguments"] += tool_call.function.arguments
                        # Gemini-specific thought signatures are preserved only when
                        # Gemini is active; other providers never receive or expose them.
                        extra = getattr(tool_call, "extra_content", None) if provider.name == "gemini" else None
                        if not extra and provider.name == "gemini":
                            extra = getattr(tool_call, "model_extra", None)
                        if isinstance(extra, dict):
                            slot["extra_content"] = extra

                self._active_provider = provider.name
                self.provider_name = provider.name
                if usage:
                    yield {"type": "usage", "input": usage[0], "output": usage[1]}
                if calls:
                    yield {"type": "tool_calls", "calls": [calls[i] for i in sorted(calls)]}
                return
            except Exception as exc:
                last_error = exc
                status = getattr(exc, "status_code", "unknown")
                log.warning("LLM provider request failed", extra={
                    "provider": provider.name,
                    "status_code": status,
                    "error_type": type(exc).__name__,
                    "fallback_available": index + 1 < len(providers) and not emitted_content and self._can_fallback(exc),
                })
                if emitted_content or not self._can_fallback(exc) or index + 1 >= len(providers):
                    break

        error_type = type(last_error).__name__ if last_error is not None else "unknown"
        raise LLMUnavailable(f"The AI service is unavailable ({error_type})") from last_error


def estimate_cost(input_tokens: int, output_tokens: int) -> float:
    """Uses configured Gemini-compatible per-million-token cost estimates."""
    s = get_settings()
    return (
        input_tokens / 1e6 * s.openai_input_cost_per_1m
        + output_tokens / 1e6 * s.openai_output_cost_per_1m
    )
