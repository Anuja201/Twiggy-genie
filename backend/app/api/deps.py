from typing import Optional

from fastapi import Depends, Header
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.models import AuthToken
from app.security import tokens
from app.services import auth_service
from app.services.auth_service import UserContext


class Auth:
    """Authenticated request: user context + the token record (for logout)."""

    def __init__(self, ctx: UserContext, record: AuthToken, token: str) -> None:
        self.ctx, self.record, self.token = ctx, record, token


def current_auth(authorization: Optional[str] = Header(default=None), db: Session = Depends(get_db)) -> Auth:
    ctx, record = auth_service.authenticate(db, authorization)
    return Auth(ctx, record, tokens.parse_bearer(authorization))


def current_ctx(auth: Auth = Depends(current_auth)) -> UserContext:
    return auth.ctx
