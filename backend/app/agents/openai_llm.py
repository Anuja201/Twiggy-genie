"""OpenAI adapter (official `openai` SDK, Chat Completions streaming with tool calling)."""
from __future__ import annotations

from typing import Any, AsyncIterator

from app.core.config import get_settings


class LLMUnavailable(RuntimeError):
    pass


class OpenAILLM:
    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        s = get_settings()
        key = api_key or s.openai_api_key
        if not key:
            raise LLMUnavailable("OPENAI_API_KEY is not configured")
        try:
            from openai import AsyncOpenAI
        except ImportError as exc:  # pragma: no cover
            raise LLMUnavailable("The 'openai' package is not installed") from exc
        self._client = AsyncOpenAI(api_key=key)
        self.model = model or s.openai_model

    async def stream(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> AsyncIterator[dict[str, Any]]:
        try:
            stream = await self._client.chat.completions.create(
                model=self.model, messages=messages, tools=tools or None, stream=True,
                stream_options={"include_usage": True}, temperature=0.2)
            acc: dict[int, dict[str, str]] = {}
            async for chunk in stream:
                if getattr(chunk, "usage", None):
                    yield {"type": "usage", "input": chunk.usage.prompt_tokens, "output": chunk.usage.completion_tokens}
                if not chunk.choices:
                    continue
                delta = chunk.choices[0].delta
                if delta.content:
                    yield {"type": "token", "text": delta.content}
                for tc in delta.tool_calls or []:
                    slot = acc.setdefault(tc.index, {"id": "", "name": "", "arguments": ""})
                    if tc.id:
                        slot["id"] = tc.id
                    if tc.function and tc.function.name:
                        slot["name"] += tc.function.name
                    if tc.function and tc.function.arguments:
                        slot["arguments"] += tc.function.arguments
            if acc:
                yield {"type": "tool_calls", "calls": [acc[i] for i in sorted(acc)]}
        except LLMUnavailable:
            raise
        except Exception as exc:
            raise LLMUnavailable(f"The AI service is unavailable: {type(exc).__name__}") from exc


def estimate_cost(input_tokens: int, output_tokens: int) -> float:
    """USD, from configurable per-million-token prices (OPENAI_*_COST_PER_1M_USD)."""
    s = get_settings()
    return input_tokens / 1e6 * s.openai_input_cost_per_1m + output_tokens / 1e6 * s.openai_output_cost_per_1m
