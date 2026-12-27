"""Application settings, read from environment variables and validated at startup.

Implemented with the standard library only so the settings layer has no third-party
dependency. Call ``get_settings()`` everywhere; call ``get_settings.cache_clear()`` in
tests after changing the environment.
"""
from __future__ import annotations

import os
import secrets
from pathlib import Path
from dotenv import load_dotenv
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from functools import lru_cache
from typing import Mapping

# Load .env from the Twiggy Genie project root
PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(PROJECT_ROOT / ".env")

_TRUE = {"1", "true", "yes", "on"}
_FALSE = {"0", "false", "no", "off"}


class ConfigError(RuntimeError):
    """Raised when required configuration is missing or unsafe."""


def _bool(env: Mapping[str, str], key: str, default: bool) -> bool:
    raw = env.get(key)
    if raw is None or raw.strip() == "":
        return default
    value = raw.strip().lower()
    if value in _TRUE:
        return True
    if value in _FALSE:
        return False
    raise ConfigError(f"{key} must be a boolean (true/false), got {raw!r}")


def _num(env: Mapping[str, str], key: str, default: str, cast):
    raw = env.get(key)
    raw = default if raw is None or raw.strip() == "" else raw.strip()
    try:
        return cast(raw)
    except (ValueError, InvalidOperation) as exc:
        raise ConfigError(f"{key} must be numeric, got {raw!r}") from exc


def _list(env: Mapping[str, str], key: str, default: str) -> tuple[str, ...]:
    raw = env.get(key)
    raw = default if raw is None else raw
    return tuple(part.strip() for part in raw.split(",") if part.strip())


def normalize_database_url(url: str) -> str:
    """Accept Supabase/Render style URLs and select the psycopg (v3) driver."""
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


@dataclass(frozen=True)
class Settings:
    environment: str
    database_url: str
    gemini_api_key: str | None
    gemini_model: str
    # Legacy names remain available to existing cost/config consumers.
    openai_api_key: str | None
    openai_model: str
    groq_api_key: str | None
    groq_model: str
    openai_input_cost_per_1m: float
    openai_output_cost_per_1m: float
    jwt_secret_key: str
    jwt_algorithm: str
    access_token_expire_minutes: int
    eval_token_expire_minutes: int
    eval_token_enabled: bool
    mcp_server_url: str
    mcp_auth_required: bool
    mcp_allowed_hosts: tuple[str, ...]
    cors_origins: tuple[str, ...]
    frontend_url: str
    backend_url: str
    order_confirmation_ttl_seconds: int
    order_simulator_enabled: bool
    order_simulator_interval_seconds: float
    maps_api_key: str | None
    high_value_threshold: Decimal
    delivery_fee: Decimal
    platform_fee: Decimal
    tax_rate: Decimal
    travel_speed_kmph: float
    road_factor: float
    min_travel_minutes: int
    enforce_open_hours: bool
    business_timezone: str
    city_centres_json: str
    max_qty_per_dish: int
    max_agent_tool_rounds: int

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> "Settings":
        env = os.environ if env is None else env
        environment = env.get("APP_ENV", "development").strip().lower()
        secret = env.get("JWT_SECRET_KEY", "").strip()
        if not secret:
            if environment == "production":
                raise ConfigError("JWT_SECRET_KEY is required in production")
            # Dev/test only: ephemeral secret, tokens die with the process.
            secret = secrets.token_urlsafe(48)
        database_url = env.get(
            "DATABASE_URL", "postgresql+psycopg://twiggy:twiggy@localhost:5432/twiggy"
        )
        settings = cls(
            environment=environment,
            database_url=normalize_database_url(database_url.strip()),
            gemini_api_key=(env.get("GEMINI_API_KEY") or env.get("OPENAI_API_KEY") or "").strip() or None,
            gemini_model=env.get("GEMINI_MODEL", "gemini-3.8-flash").strip(),
            openai_api_key=(env.get("GEMINI_API_KEY") or env.get("OPENAI_API_KEY") or "").strip() or None,
            openai_model=env.get("GEMINI_MODEL", "gemini-3.8-flash").strip(),
            groq_api_key=(env.get("GROQ_API_KEY") or "").strip() or None,
            groq_model=env.get("GROQ_MODEL", "openai/gpt-oss-120b").strip(),
            openai_input_cost_per_1m=_num(env, "OPENAI_INPUT_COST_PER_1M_USD", "0", float),
            openai_output_cost_per_1m=_num(env, "OPENAI_OUTPUT_COST_PER_1M_USD", "0", float),
            jwt_secret_key=secret,
            jwt_algorithm=env.get("JWT_ALGORITHM", "HS256").strip(),
            access_token_expire_minutes=_num(env, "ACCESS_TOKEN_EXPIRE_MINUTES", "1440", int),
            eval_token_expire_minutes=_num(env, "EVAL_TOKEN_EXPIRE_MINUTES", "1440", int),
            eval_token_enabled=_bool(env, "EVAL_TOKEN_ENABLED", True),
            mcp_server_url=env.get("MCP_SERVER_URL", "http://localhost:8000/mcp").strip(),
            mcp_auth_required=_bool(env, "MCP_AUTH_REQUIRED", True),
            mcp_allowed_hosts=_list(env, "MCP_ALLOWED_HOSTS", ""),
            cors_origins=_list(env, "CORS_ORIGINS", "http://localhost:3000"),
            frontend_url=env.get("FRONTEND_URL", "http://localhost:3000").strip(),
            backend_url=env.get("BACKEND_URL", "http://localhost:8000").strip(),
            order_confirmation_ttl_seconds=_num(env, "ORDER_CONFIRMATION_TTL_SECONDS", "300", int),
            order_simulator_enabled=_bool(env, "ORDER_SIMULATOR_ENABLED", True),
            order_simulator_interval_seconds=_num(env, "ORDER_SIMULATOR_INTERVAL_SECONDS", "20", float),
            maps_api_key=(env.get("MAPS_API_KEY") or "").strip() or None,
            high_value_threshold=_num(env, "HIGH_VALUE_THRESHOLD", "2000", Decimal),
            delivery_fee=_num(env, "DELIVERY_FEE", "0", Decimal),
            platform_fee=_num(env, "PLATFORM_FEE", "0", Decimal),
            tax_rate=_num(env, "TAX_RATE", "0", Decimal),
            travel_speed_kmph=_num(env, "TRAVEL_SPEED_KMPH", "20", float),
            road_factor=_num(env, "ROAD_FACTOR", "1.3", float),
            min_travel_minutes=_num(env, "MIN_TRAVEL_MINUTES", "5", int),
            enforce_open_hours=_bool(env, "ENFORCE_OPEN_HOURS", True),
            business_timezone=env.get("BUSINESS_TIMEZONE", "Asia/Kolkata").strip(),
            city_centres_json=env.get("CITY_CENTRES_JSON", "").strip(),
            max_qty_per_dish=_num(env, "MAX_QTY_PER_DISH", "20", int),
            max_agent_tool_rounds=_num(env, "MAX_AGENT_TOOL_ROUNDS", "8", int),
        )
        settings.validate()
        return settings

    def validate(self) -> None:
        problems: list[str] = []
        if self.environment not in {"development", "test", "production"}:
            problems.append("APP_ENV must be development, test or production")
        if self.jwt_algorithm not in {"HS256", "HS384", "HS512"}:
            problems.append("JWT_ALGORITHM must be one of HS256, HS384, HS512")
        if self.order_confirmation_ttl_seconds <= 0:
            problems.append("ORDER_CONFIRMATION_TTL_SECONDS must be positive")
        if self.groq_api_key and not self.groq_model:
            problems.append("GROQ_MODEL must be non-empty when GROQ_API_KEY is configured")
        if self.order_simulator_interval_seconds <= 0:
            problems.append("ORDER_SIMULATOR_INTERVAL_SECONDS must be positive")
        if self.travel_speed_kmph <= 0 or self.road_factor < 1:
            problems.append("TRAVEL_SPEED_KMPH must be >0 and ROAD_FACTOR >=1")
        if not (Decimal(0) <= self.tax_rate < Decimal(1)):
            problems.append("TAX_RATE must be in [0, 1)")
        if self.delivery_fee < 0 or self.platform_fee < 0 or self.high_value_threshold <= 0:
            problems.append("fees must be >= 0 and HIGH_VALUE_THRESHOLD > 0")
        if not self.database_url.startswith(("postgresql", "sqlite")):
            problems.append("DATABASE_URL must be a PostgreSQL (or, for tests, SQLite) URL")
        if self.is_production:
            if len(self.jwt_secret_key) < 32:
                problems.append("JWT_SECRET_KEY must be at least 32 characters in production")
            if not self.mcp_auth_required:
                problems.append("MCP_AUTH_REQUIRED must be true in production")
            if self.database_url.startswith("sqlite"):
                problems.append("SQLite is not allowed in production")
        if problems:
            raise ConfigError("; ".join(problems))


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings.from_env()
