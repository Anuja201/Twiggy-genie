"""JWT issuing/verification with server-side revocation.

Every token carries a ``jti`` stored in ``auth_tokens``. Logout sets ``revoked_at``; verification
checks signature, ``exp`` and the revocation row, so logged-out and expired tokens are rejected.
The same token format is the MCP Bearer token (identity always comes from the verified token).
"""
from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone

import jwt
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import unauthorized
from app.models import AuthToken, User


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def issue_token(session: Session, user_id: str, kind: str = "user", minutes: int | None = None) -> tuple[str, int]:
    """Create and persist a token. Returns (token, expires_in_seconds)."""
    s = get_settings()
    minutes = minutes if minutes is not None else (
        s.eval_token_expire_minutes if kind == "eval" else s.access_token_expire_minutes)
    now = datetime.now(timezone.utc)
    exp = now + timedelta(minutes=minutes)
    jti = secrets.token_urlsafe(24)
    session.add(AuthToken(jti=jti, user_id=user_id, kind=kind, expires_at=exp))
    session.flush()
    token = jwt.encode({"sub": user_id, "jti": jti, "iat": int(now.timestamp()), "exp": int(exp.timestamp()),
                        "kind": kind}, s.jwt_secret_key, algorithm=s.jwt_algorithm)
    return token, int(minutes * 60)


def verify_token(session: Session, token: str) -> tuple[User, AuthToken]:
    s = get_settings()
    try:
        claims = jwt.decode(token, s.jwt_secret_key, algorithms=[s.jwt_algorithm], options={"require": ["exp", "sub", "jti"]})
    except jwt.ExpiredSignatureError:
        raise unauthorized("Token has expired") from None
    except jwt.PyJWTError:
        raise unauthorized("Invalid token") from None
    record = session.get(AuthToken, claims["jti"])
    if record is None or record.user_id != claims["sub"]:
        raise unauthorized("Invalid token")
    if record.revoked_at is not None:
        raise unauthorized("Token has been revoked")
    if _aware(record.expires_at) <= datetime.now(timezone.utc):
        raise unauthorized("Token has expired")
    user = session.get(User, claims["sub"])
    if user is None or not user.is_active:
        raise unauthorized("Invalid token")
    return user, record


def revoke_token(session: Session, record: AuthToken) -> None:
    if record.revoked_at is None:
        record.revoked_at = datetime.now(timezone.utc)
        session.flush()


def parse_bearer(header_value: str | None) -> str:
    if not header_value:
        raise unauthorized("Missing Authorization header")
    scheme, _, token = header_value.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise unauthorized("Authorization header must be 'Bearer <token>'")
    return token.strip()
