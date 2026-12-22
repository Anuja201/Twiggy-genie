from typing import List

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.deps import Auth, current_auth, current_ctx
from app.core.config import get_settings
from app.core.db import get_db
from app.core.errors import DomainError
from app.schemas.api import AddressIn, EvalTokenIn, LoginIn, ProfileUpdateIn, SignupIn
from app.services import auth_service
from app.services.auth_service import UserContext

router = APIRouter(prefix="/api", tags=["auth"])


@router.post("/auth/signup", status_code=201)
def signup(body: SignupIn, db: Session = Depends(get_db)):
    data = body.model_dump()
    return auth_service.signup(db, **data)


@router.post("/auth/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    return auth_service.login(db, email=body.email, password=body.password)


@router.post("/auth/logout", status_code=204)
def logout(auth: Auth = Depends(current_auth), db: Session = Depends(get_db)):
    auth_service.logout(db, auth.record)
    return Response(status_code=204)


@router.get("/me")
def me(ctx: UserContext = Depends(current_ctx), db: Session = Depends(get_db)):
    return auth_service.profile_view(db, ctx.user_id)


@router.put("/me/profile")
def update_profile(body: ProfileUpdateIn, ctx: UserContext = Depends(current_ctx), db: Session = Depends(get_db)):
    return auth_service.update_profile(db, ctx.user_id, body.model_dump(exclude_unset=True))


@router.get("/me/addresses")
def addresses(ctx: UserContext = Depends(current_ctx), db: Session = Depends(get_db)) -> List[dict]:
    return auth_service.list_addresses(db, ctx.user_id)


@router.post("/me/addresses", status_code=201)
def add_address(body: AddressIn, ctx: UserContext = Depends(current_ctx), db: Session = Depends(get_db)):
    return auth_service.add_address(db, ctx.user_id, body.model_dump())


@router.put("/me/addresses/{address_id}")
def update_address(address_id: str, body: AddressIn, ctx: UserContext = Depends(current_ctx), db: Session = Depends(get_db)):
    return auth_service.update_address(db, ctx.user_id, address_id, body.model_dump())


@router.delete("/me/addresses/{address_id}", status_code=204)
def delete_address(address_id: str, ctx: UserContext = Depends(current_ctx), db: Session = Depends(get_db)):
    auth_service.delete_address(db, ctx.user_id, address_id)
    return Response(status_code=204)


@router.post("/eval/token")
def eval_token(body: EvalTokenIn, db: Session = Depends(get_db)):
    """Evaluation contract: every call creates a fresh user and returns a Bearer token usable on /mcp."""
    if not get_settings().eval_token_enabled:
        raise DomainError("EVAL_TOKEN_DISABLED", "The evaluation token endpoint is disabled.", 404)
    token = auth_service.create_eval_user(db, diet=body.diet, allergens=body.allergens, city=body.city, budget=body.budget)
    return {"token": token}
