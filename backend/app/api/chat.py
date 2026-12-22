import json
from typing import Any, AsyncIterator, Dict, List, Optional

import anyio
from fastapi import APIRouter, Depends
from sse_starlette.sse import EventSourceResponse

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


def _load_conversation(user_id: str, conversation_id: Optional[str], first_message: str):
    """Return (conversation_id, history[], profile). Ownership enforced."""
    with session_scope() as s:
        profile = auth_service.profile_view(s, user_id)
        if conversation_id:
            conv = s.get(Conversation, conversation_id)
            if conv is None or conv.user_id != user_id:
                raise not_found("Conversation", "CONVERSATION_NOT_FOUND")
        else:
            conv = Conversation(user_id=user_id, title=first_message.strip()[:60] or "New conversation")
            s.add(conv)
            s.flush()
        history = [{"role": m.role, "content": m.content, "tool_calls": m.tool_calls} for m in conv.messages]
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


def _frame(event: str, data: Any) -> Dict[str, str]:
    return {"event": event, "data": json.dumps(data, default=str)}


@router.post("/chat")
async def chat(body: ChatIn, auth: Auth = Depends(current_auth)):
    user_id, token = auth.ctx.user_id, auth.token
    conversation_id, history, profile = await anyio.to_thread.run_sync(_load_conversation, user_id, body.conversation_id, body.message)
    settings = get_settings()

    async def events() -> AsyncIterator[Dict[str, str]]:
        yield _frame("conversation", {"conversation_id": conversation_id})
        text, calls = "", []
        try:
            llm = OpenAILLM()
            async with McpToolClient(settings.mcp_server_url, token) as mcp:
                agent = GenieAgent(llm, mcp, profile, settings.max_agent_tool_rounds)
                async for ev in agent.run_turn(history, body.message):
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
            await anyio.to_thread.run_sync(_save_turn, conversation_id, body.message, text, calls)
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
