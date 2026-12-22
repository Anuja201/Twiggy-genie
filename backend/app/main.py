"""ASGI entry point: `uvicorn app.main:app`.

One process serves the REST Commerce API (FastAPI) and the remote MCP server (/mcp,
Streamable HTTP). Requests whose path starts with /mcp go to the MCP app; everything else
goes to FastAPI. The order-status simulator runs as a background task in the lifespan.
"""
import asyncio
import contextlib
from contextlib import asynccontextmanager

import anyio
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api import auth as auth_routes
from app.api import chat as chat_routes
from app.api import commerce as commerce_routes
from app.core.config import get_settings
from app.core.db import get_engine, init_engine, session_scope
from app.core.errors import DomainError
from app.core.logging import configure_logging, get_logger
from app.mcp.server import build_mcp_app
from app.services import order_service
from app.services.tool_backend import CommerceToolBackend

log = get_logger("app")


def _tick(interval: float) -> int:
    with session_scope() as s:
        return order_service.advance_orders(s, interval)


async def simulator_loop(interval: float) -> None:
    while True:
        try:
            moved = await anyio.to_thread.run_sync(_tick, interval)
            if moved:
                log.info("simulator advanced orders", extra={"count": moved})
        except Exception:
            log.exception("simulator tick failed")
        await asyncio.sleep(max(1.0, interval / 4))


def create_app() -> "Combined":
    settings = get_settings()
    configure_logging()
    init_engine()
    mcp_app = build_mcp_app(CommerceToolBackend(), auth_required=settings.mcp_auth_required,
                            allowed_hosts=settings.mcp_allowed_hosts)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        task = None
        inner = mcp_app.inner  # type: ignore[attr-defined]
        async with inner.router.lifespan_context(inner):  # MCP session manager
            if settings.order_simulator_enabled:
                task = asyncio.create_task(simulator_loop(settings.order_simulator_interval_seconds))
            try:
                yield
            finally:
                if task:
                    task.cancel()
                    with contextlib.suppress(asyncio.CancelledError):
                        await task

    api = FastAPI(title="Twiggy Genie API", version="1.0.0", lifespan=lifespan,
                  description="Commerce API + (at /mcp) the remote MCP server.")
    api.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins), allow_credentials=False,
                       allow_methods=["*"], allow_headers=["Authorization", "Content-Type"], expose_headers=["Content-Type"])

    def envelope(status: int, code: str, message: str, details=None, headers=None) -> JSONResponse:
        err = {"code": code, "message": message}
        if details:
            err["details"] = details
        return JSONResponse({"error": err}, status_code=status, headers=headers)

    @api.exception_handler(DomainError)
    async def _domain(_: Request, exc: DomainError):
        headers = {"WWW-Authenticate": "Bearer"} if exc.status == 401 else None
        return envelope(exc.status, exc.code, exc.message, exc.details, headers)

    @api.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError):
        fields = [{"loc": list(e["loc"]), "msg": e["msg"]} for e in exc.errors()]
        return envelope(422, "VALIDATION_ERROR", "Invalid request data", {"fields": fields})

    @api.exception_handler(StarletteHTTPException)
    async def _http(_: Request, exc: StarletteHTTPException):
        return envelope(exc.status_code, "HTTP_ERROR", str(exc.detail))

    @api.exception_handler(OperationalError)
    async def _db(_: Request, exc: OperationalError):
        log.error("database error", extra={"error": type(exc).__name__})
        return envelope(503, "DATABASE_UNAVAILABLE", "The database is temporarily unavailable. Please retry.")

    @api.exception_handler(Exception)
    async def _unhandled(_: Request, exc: Exception):
        log.exception("unhandled error")
        return envelope(500, "INTERNAL_ERROR", "Something went wrong.")

    @api.get("/health", tags=["system"])
    def health():
        return {"status": "ok"}

    @api.get("/health/ready", tags=["system"])
    def ready():
        try:
            with get_engine().connect() as conn:
                conn.execute(text("SELECT 1"))
            return {"status": "ok", "database": "up", "mcp_auth_required": settings.mcp_auth_required}
        except Exception:
            return JSONResponse({"status": "degraded", "database": "down"}, status_code=503)

    for r in (auth_routes.router, commerce_routes.router, chat_routes.router):
        api.include_router(r)

    return Combined(api, mcp_app)


class Combined:
    """Route /mcp[/...] to the MCP app, everything else (and lifespan) to FastAPI."""

    def __init__(self, api: FastAPI, mcp_app) -> None:
        self.api, self.mcp_app = api, mcp_app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and (scope["path"] == "/mcp" or scope["path"].startswith("/mcp/")):
            await self.mcp_app(scope, receive, send)
        else:
            await self.api(scope, receive, send)


app = create_app()
