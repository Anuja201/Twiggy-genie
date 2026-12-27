import asyncio
import json
import time
from typing import Any, AsyncIterator, Dict, List, Optional

import anyio
from fastapi import APIRouter, Depends
from sse_starlette.sse import EventSourceResponse
from sqlalchemy import select

from app.agents.genie import GenieAgent
from app.agents.mcp_client import McpToolClient, McpUnavailable
from app.agents.openai_llm import LLMUnavailable, OpenAILLM
from app.api.deps import Auth, current_auth
from app.core.config import get_settings
from app.core.db import session_scope
from app.core.errors import not_found
from app.core.logging import get_logger
from app.models import Conversation, ConversationMessage
from app.schemas.api import ChatIn
from app.services import auth_service, cart_service
from app.services.order_service import iso

router = APIRouter(prefix="/api", tags=["chat"])
log = get_logger("chat")


def _load_conversation(user_id: str, conversation_id: Optional[str], first_message: str,
                      timings: dict[str, float] | None = None):
    """Return (conversation_id, history[], profile). Ownership enforced."""
    db_started = time.perf_counter()
    with session_scope() as s:
        profile_started = time.perf_counter()
        profile = auth_service.profile_view(s, user_id)
        if timings is not None:
            timings["profile_load_ms"] = round((time.perf_counter() - profile_started) * 1000, 2)
        conversation_started = time.perf_counter()
        if conversation_id:
            conv = s.get(Conversation, conversation_id)
            if conv is None or conv.user_id != user_id:
                raise not_found("Conversation", "CONVERSATION_NOT_FOUND")
        else:
            conv = Conversation(user_id=user_id, title=first_message.strip()[:60] or "New conversation")
            s.add(conv)
            s.flush()
        if timings is not None:
            timings["conversation_load_ms"] = round((time.perf_counter() - conversation_started) * 1000, 2)
        history_started = time.perf_counter()
        stored_messages = s.scalars(
            select(ConversationMessage)
            .where(ConversationMessage.conversation_id == conv.id)
            .order_by(ConversationMessage.id)
        ).all()
        history = [{"role": m.role, "content": m.content, "tool_calls": m.tool_calls} for m in stored_messages]
        if timings is not None:
            timings["history_load_ms"] = round((time.perf_counter() - history_started) * 1000, 2)
            timings["db_load_ms"] = round((time.perf_counter() - db_started) * 1000, 2)
        return conv.id, history, profile


def _save_turn(conversation_id: str, user_message: str, assistant_text: str, tool_calls: List[Dict[str, Any]]):
    with session_scope() as s:
        conv = s.get(Conversation, conversation_id)
        s.add(ConversationMessage(conversation_id=conv.id, role="user", content=user_message))
        s.add(ConversationMessage(conversation_id=conv.id, role="assistant", content=assistant_text or "(no response)",
                                  tool_calls=tool_calls or None))


def _cart_for(user_id: str):
    with session_scope() as s:
        return cart_service.cart_view(s, auth_service.context_for(s, user_id))


def _build_llm() -> tuple[OpenAILLM, float]:
    started = time.perf_counter()
    llm = OpenAILLM()
    return llm, round((time.perf_counter() - started) * 1000, 2)


class _UnavailableLLM:
    """Let the agent run its authenticated database fallback when no provider is configured."""
    provider_name = None

    def __init__(self, reason: str) -> None:
        self.reason = reason

    async def stream(self, messages, tools):
        raise LLMUnavailable(self.reason)
        yield  # pragma: no cover - keeps this an async generator


def _frame(event: str, data: Any) -> Dict[str, str]:
    return {"event": event, "data": json.dumps(data, default=str)}


@router.post("/chat")
async def chat(body: ChatIn, auth: Auth = Depends(current_auth)):
    request_started = time.perf_counter()
    user_id, token = auth.ctx.user_id, auth.token
    load_timings: dict[str, float] = {}
    conversation_id, history, profile = await anyio.to_thread.run_sync(
        _load_conversation, user_id, body.conversation_id, body.message, load_timings)
    settings = get_settings()

    async def events() -> AsyncIterator[Dict[str, str]]:
        yield _frame("conversation", {"conversation_id": conversation_id})
        text, calls = "", []
        first_token_ms: float | None = None
        llm_init_ms = 0.0
        mcp_init_ms = 0.0
        mcp_schema_cache_hit = False
        agent: GenieAgent | None = None
        save_ms = 0.0
        llm_init_task: asyncio.Task[tuple[OpenAILLM, float]] | None = None
        try:
            llm_init_task = asyncio.create_task(anyio.to_thread.run_sync(_build_llm))
            mcp_started = time.perf_counter()
            async with McpToolClient(settings.mcp_server_url, token) as mcp:
                mcp_init_ms = round((time.perf_counter() - mcp_started) * 1000, 2)
                mcp_schema_cache_hit = mcp.tool_schema_cache_hit
                try:
                    llm, llm_init_ms = await llm_init_task
                except LLMUnavailable as exc:
                    llm = _UnavailableLLM(str(exc))
                agent = GenieAgent(llm, mcp, profile, settings.max_agent_tool_rounds)
                async for ev in agent.run_turn(history, body.message):
                    if ev["event"] == "token" and first_token_ms is None:
                        first_token_ms = round((time.perf_counter() - request_started) * 1000, 2)
                    yield _frame(ev["event"], ev["data"])
                    if ev["event"] == "token":
                        text += ev["data"]["text"]
                    if ev["event"] == "tool_result" and ev["data"].get("cart_changed"):
                        yield _frame("cart", await anyio.to_thread.run_sync(_cart_for, user_id))
                calls = agent.stats.tool_calls
        except LLMUnavailable as exc:
            log.warning("llm unavailable", extra={"reason": str(exc)})
            yield _frame("error", {"message": "The AI assistant is unavailable right now. You can still use the cart and checkout pages."})
        except McpUnavailable as exc:
            log.warning("mcp unavailable", extra={"reason": str(exc)})
            yield _frame("error", {"message": "The ordering service is unavailable right now. Please try again shortly."})
        except Exception:  # never leak internals to the browser
            log.exception("chat failure")
            yield _frame("error", {"message": "Something went wrong. Please try again."})
        finally:
            if llm_init_task is not None and not llm_init_task.done():
                llm_init_task.cancel()
            if llm_init_task is not None:
                await asyncio.gather(llm_init_task, return_exceptions=True)
            save_started = time.perf_counter()
            await anyio.to_thread.run_sync(_save_turn, conversation_id, body.message, text, calls)
            save_ms = round((time.perf_counter() - save_started) * 1000, 2)
            stats = agent.stats if agent is not None else None
            log.info("chat performance", extra={
                "profile_load_ms": load_timings.get("profile_load_ms", 0.0),
                "conversation_load_ms": load_timings.get("conversation_load_ms", 0.0),
                "history_load_ms": load_timings.get("history_load_ms", 0.0),
                "db_load_ms": load_timings.get("db_load_ms", 0.0),
                "llm_client_init_ms": llm_init_ms,
                "mcp_connect_and_tools_ms": mcp_init_ms,
                "mcp_schema_cache_hit": mcp_schema_cache_hit,
                "llm_provider": getattr(agent.llm, "provider_name", None) if agent else None,
                "llm_roundtrip_ms": stats.llm_roundtrip_ms if stats else [],
                "mcp_tool_timings": stats.mcp_tool_ms if stats else [],
                "search_cache_hits": stats.cached_search_hits if stats else 0,
                "model_rounds": stats.rounds if stats else 0,
                "tool_call_count": len(stats.tool_calls) if stats else 0,
                "history_message_count": len(history),
                "model_context_message_count": stats.context_message_count if stats else 0,
                "time_to_first_token_ms": first_token_ms,
                "save_turn_ms": save_ms,
                "total_ms": round((time.perf_counter() - request_started) * 1000, 2),
            })
        yield _frame("done", {"conversation_id": conversation_id})

    return EventSourceResponse(events())


@router.get("/conversations")
def conversations(auth: Auth = Depends(current_auth)):
    with session_scope() as s:
        rows = s.query(Conversation).filter(Conversation.user_id == auth.ctx.user_id).order_by(Conversation.updated_at.desc()).limit(50).all()
        return {"conversations": [{"id": c.id, "title": c.title, "updated_at": iso(c.updated_at)} for c in rows]}


@router.get("/conversations/{conversation_id}")
def conversation(conversation_id: str, auth: Auth = Depends(current_auth)):
    with session_scope() as s:
        c = s.get(Conversation, conversation_id)
        if c is None or c.user_id != auth.ctx.user_id:
            raise not_found("Conversation", "CONVERSATION_NOT_FOUND")
        return {"id": c.id, "title": c.title, "messages": [
            {"role": m.role, "content": m.content, "created_at": iso(m.created_at),
             "tool_calls": [{k: t.get(k) for k in ("id", "name", "label", "ok", "summary")} for t in (m.tool_calls or [])]}
            for m in c.messages]}
