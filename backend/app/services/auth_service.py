"""Signup/login, profile, address management and the evaluation-token flow."""
from __future__ import annotations

import secrets
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.commerce import rules
from app.commerce.eta import CITY_CENTRES
from app.core.errors import DomainError, conflict, not_found, unauthorized, validation_error
from app.models import Address, AuthToken, User, UserProfile
from app.security import passwords, tokens

CITIES = tuple(CITY_CENTRES)


@dataclass(frozen=True)
class UserContext:
    """Everything the guardrails need about the authenticated user (loaded from the DB)."""
    user_id: str
    name: str
    email: str
    city: str
    diet: str
    allergens: frozenset[str]
    default_budget: Decimal | None


def validate_profile_fields(city: str | None, diet: str | None) -> None:
    if city is not None and city not in CITIES:
        raise validation_error(f"city must be one of {', '.join(CITIES)}")
    if diet is not None and diet not in rules.DIETS:
        raise validation_error(f"diet must be one of {', '.join(rules.DIETS)}")


def normalize_user_allergens(raw: list[str] | None) -> list[str]:
    try:
        return sorted(rules.normalize_allergens(raw or []))
    except rules.UnsupportedAllergen as exc:
        raise validation_error(
            f"Unsupported allergen {exc.raw!r}. Supported: {', '.join(sorted(rules.ALLERGEN_VOCAB))}. "
            "Allergens outside this list cannot be verified against the menu.") from None


def context_for(session: Session, user_id: str) -> UserContext:
    user = session.get(User, user_id)
    if user is None or user.profile is None:
        raise unauthorized("Unknown user")
    p = user.profile
    return UserContext(user.id, p.name, user.email, p.city, p.diet, frozenset(p.allergens or []), p.default_budget)


def authenticate(session: Session, bearer_header: str | None) -> tuple[UserContext, AuthToken]:
    token = tokens.parse_bearer(bearer_header)
    user, record = tokens.verify_token(session, token)
    return context_for(session, user.id), record


def _profile_view(ctx: UserContext) -> dict:
    return {"id": ctx.user_id, "email": ctx.email, "name": ctx.name, "city": ctx.city, "diet": ctx.diet,
            "allergens": sorted(ctx.allergens),
            "default_budget": float(ctx.default_budget) if ctx.default_budget is not None else None}


def profile_view(session: Session, user_id: str) -> dict:
    return _profile_view(context_for(session, user_id))


def _address_view(a: Address) -> dict:
    return {"id": a.id, "label": a.label, "line1": a.line1, "city": a.city, "lat": a.lat, "lng": a.lng,
            "is_default": a.is_default}


def signup(session: Session, *, name: str, email: str, password: str, city: str, diet: str,
           allergens: list[str], default_budget: float | None, address: dict | None) -> dict:
    validate_profile_fields(city, diet)
    if len(password) < 8:
        raise validation_error("password must be at least 8 characters")
    email = email.strip().lower()
    if "@" not in email or len(email) > 320:
        raise validation_error("a valid email is required")
    clean = normalize_user_allergens(allergens)
    user = User(email=email, password_hash=passwords.hash_password(password))
    user.profile = UserProfile(name=name.strip() or email, city=city, diet=diet, allergens=clean,
                               default_budget=Decimal(str(default_budget)) if default_budget else None)
    session.add(user)
    try:
        session.flush()
    except IntegrityError:
        session.rollback()
        raise conflict("EMAIL_TAKEN", "An account with this email already exists") from None
    if address:
        add_address(session, user.id, dict(address, city=address.get("city") or city, is_default=True))
    token, ttl = tokens.issue_token(session, user.id)
    return {"access_token": token, "token_type": "bearer", "expires_in": ttl,
            "user": {"id": user.id, "email": user.email, "name": user.profile.name}}


def login(session: Session, *, email: str, password: str) -> dict:
    user = session.scalar(select(User).where(User.email == email.strip().lower()))
    stored = user.password_hash if user else passwords.DUMMY_HASH
    ok = passwords.verify_password(password, stored)
    if not user or not ok or not user.is_active or user.is_eval:
        raise unauthorized("Invalid email or password")
    token, ttl = tokens.issue_token(session, user.id)
    return {"access_token": token, "token_type": "bearer", "expires_in": ttl,
            "user": {"id": user.id, "email": user.email, "name": user.profile.name}}


def logout(session: Session, record: AuthToken) -> None:
    tokens.revoke_token(session, record)


def update_profile(session: Session, user_id: str, changes: dict) -> dict:
    user = session.get(User, user_id)
    p = user.profile
    validate_profile_fields(changes.get("city"), changes.get("diet"))
    if changes.get("name") is not None:
        p.name = changes["name"].strip() or p.name
    if changes.get("city") is not None:
        p.city = changes["city"]
    if changes.get("diet") is not None:
        p.diet = changes["diet"]
    if changes.get("allergens") is not None:
        p.allergens = normalize_user_allergens(changes["allergens"])
    if "default_budget" in changes:
        b = changes["default_budget"]
        p.default_budget = Decimal(str(b)) if b else None
    session.flush()
    return profile_view(session, user_id)


# --- Addresses --------------------------------------------------------------------------
def list_addresses(session: Session, user_id: str) -> list[dict]:
    rows = session.scalars(select(Address).where(Address.user_id == user_id).order_by(Address.created_at)).all()
    return [_address_view(a) for a in rows]


def _clear_default(session: Session, user_id: str) -> None:
    session.execute(update(Address).where(Address.user_id == user_id).values(is_default=False))


def add_address(session: Session, user_id: str, data: dict) -> dict:
    if data.get("city") not in CITIES:
        raise validation_error(f"city must be one of {', '.join(CITIES)}")
    first = session.scalar(select(Address.id).where(Address.user_id == user_id).limit(1)) is None
    make_default = bool(data.get("is_default")) or first
    if make_default:
        _clear_default(session, user_id)
    a = Address(user_id=user_id, label=data.get("label") or "Home", line1=data["line1"], city=data["city"],
                lat=data.get("lat"), lng=data.get("lng"), is_default=make_default)
    session.add(a)
    session.flush()
    return _address_view(a)


def _owned_address(session: Session, user_id: str, address_id: str) -> Address:
    a = session.get(Address, address_id)
    if a is None or a.user_id != user_id:  # same error for "missing" and "someone else's"
        raise not_found("Address", "ADDRESS_NOT_FOUND")
    return a


def update_address(session: Session, user_id: str, address_id: str, data: dict) -> dict:
    a = _owned_address(session, user_id, address_id)
    if data.get("city") not in CITIES:
        raise validation_error(f"city must be one of {', '.join(CITIES)}")
    if data.get("is_default"):
        _clear_default(session, user_id)
        a.is_default = True
    a.label, a.line1, a.city = data.get("label") or a.label, data["line1"], data["city"]
    a.lat, a.lng = data.get("lat"), data.get("lng")
    session.flush()
    return _address_view(a)


def delete_address(session: Session, user_id: str, address_id: str) -> None:
    a = _owned_address(session, user_id, address_id)
    was_default = a.is_default
    session.delete(a)
    session.flush()
    if was_default:
        nxt = session.scalar(select(Address).where(Address.user_id == user_id).order_by(Address.created_at).limit(1))
        if nxt:
            nxt.is_default = True


def default_address(session: Session, user_id: str) -> Address | None:
    return session.scalar(select(Address).where(Address.user_id == user_id, Address.is_default.is_(True)).limit(1)) \
        or session.scalar(select(Address).where(Address.user_id == user_id).order_by(Address.created_at).limit(1))


# --- Evaluation token ---------------------------------------------------------------------
def create_eval_user(session: Session, *, diet: str, allergens: list[str], city: str, budget: float | None) -> str:
    """POST /api/eval/token: a fresh user per call; returns a Bearer token that works on MCP."""
    validate_profile_fields(city, diet)
    clean = normalize_user_allergens(allergens)
    uid_hint = secrets.token_hex(8)
    user = User(email=f"eval-{uid_hint}@eval.twiggy.invalid", password_hash=passwords.hash_password(secrets.token_urlsafe(24)),
                is_eval=True)
    user.profile = UserProfile(name=f"Eval User {uid_hint[:6]}", city=city, diet=diet, allergens=clean,
                               default_budget=Decimal(str(budget)) if budget else None)
    session.add(user)
    session.flush()
    # Evaluation users get a labelled placeholder address so the order flow is testable end to end.
    add_address(session, user.id, {"label": "Eval address", "line1": f"Evaluation delivery address, {city}",
                                   "city": city, "is_default": True})
    token, _ = tokens.issue_token(session, user.id, kind="eval")
    return token
