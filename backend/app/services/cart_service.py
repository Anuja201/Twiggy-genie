"""Cart management. Every operation re-validates against live DB data and the guardrails."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload, selectinload

from app.commerce import eta as eta_mod
from app.commerce import pricing, rules
from app.core.config import get_settings
from app.core.errors import DomainError, not_found, validation_error
from app.models import Cart, CartItem, Dish, Restaurant
from app.services import auth_service
from app.services import common as C
from app.services.auth_service import UserContext


@dataclass
class CartEval:
    cart: Cart | None
    restaurant: Restaurant | None
    lines: list[tuple[Dish, int]] = field(default_factory=list)
    price: pricing.PriceBreakdown = field(default_factory=lambda: pricing.PriceBreakdown(Decimal("0.00"), (), Decimal("0.00")))
    issues: list[dict[str, str]] = field(default_factory=list)
    budget: Decimal | None = None
    eta_minutes: int | None = None
    eta_source: str = "unknown"

    @property
    def within_budget(self) -> bool:
        return self.budget is None or self.price.total <= self.budget

    @property
    def ok(self) -> bool:
        return not self.issues


def active_cart(session: Session, user_id: str, create: bool = False) -> Cart | None:
    cart_query = (select(Cart).options(selectinload(Cart.items).joinedload(CartItem.dish))
                  .where(Cart.user_id == user_id, Cart.status == "ACTIVE"))
    cart = session.scalar(cart_query)
    if cart is None and create:
        cart = Cart(user_id=user_id)
        session.add(cart)
        try:
            session.flush()
        except IntegrityError:  # concurrent creation: the partial unique index protects us
            session.rollback()
            cart = session.scalar(cart_query)
    return cart


def _dish_issues(ctx: UserContext, d: Dish, r: Restaurant | None, now: datetime | None) -> list[dict[str, str]]:
    issues: list[dict[str, str]] = []
    if not d.is_available:
        issues.append({"dish_id": d.id, "code": "DISH_UNAVAILABLE", "message": f"{d.name} is currently unavailable."})
    if r is not None:
        ok, reason = C.restaurant_status(r, now)
        if not ok:
            issues.append({"dish_id": d.id, "code": "RESTAURANT_CLOSED", "message": f"{r.name}: {reason}"})
    verdict = rules.check_dish(rules.DishFacts.of(d), ctx.diet, ctx.allergens)
    for v in verdict.violations:
        issues.append({"dish_id": d.id, "code": v.code, "message": v.message})
    return issues


def evaluate(session: Session, ctx: UserContext, cart: Cart | None, budget: float | Decimal | None = None,
             now: datetime | None = None) -> CartEval:
    """Recompute everything from the database (the DB is the source of truth)."""
    s = get_settings()
    explicit = Decimal(str(budget)) if budget is not None else None
    ev = CartEval(cart=cart, restaurant=None, budget=rules.effective_budget(ctx.default_budget, explicit))
    if cart is None or not cart.items:
        return ev
    rest_ids = set()
    for item in cart.items:
        ev.lines.append((item.dish, item.quantity))
        rest_ids.add(item.dish.restaurant_id)
    if len(rest_ids) > 1:
        ev.issues.append({"dish_id": "", "code": "MULTIPLE_RESTAURANTS", "message": "A cart can contain dishes from one restaurant only."})
    ev.restaurant = session.get(Restaurant, next(iter(rest_ids)))
    for d, _q in ev.lines:
        ev.issues.extend(_dish_issues(ctx, d, ev.restaurant, now))
    ev.price = pricing.compute_price(pricing.line_subtotal([(d.price, q) for d, q in ev.lines]), C.pricing_cfg(s))
    if not ev.within_budget:
        ev.issues.append({"dish_id": "", "code": "BUDGET_EXCEEDED",
                          "message": f"Total ₹{ev.price.total} exceeds your budget of ₹{ev.budget}."})
    # ETA: slowest dish preparation + travel from restaurant to the delivery location
    address = auth_service.default_address(session, ctx.user_id)
    loc = C.user_location(ctx.city, address, s)
    travel, _km, src = C.travel_for(ev.restaurant, loc, s)
    preps = [d.prep_minutes for d, _ in ev.lines]
    ev.eta_minutes = eta_mod.eta_minutes(max(preps) if preps and None not in preps else None, travel)
    ev.eta_source = src
    return ev


def cart_view(session: Session, ctx: UserContext, budget: float | None = None, now: datetime | None = None) -> dict[str, Any]:
    s = get_settings()
    cart = active_cart(session, ctx.user_id)
    ev = evaluate(session, ctx, cart, budget, now)
    items = [{"dish_id": d.id, "name": d.name, "quantity": q, "unit_price": float(d.price),
              "line_total": float(pricing.money(d.price * q)), "spice_level": d.spice_level, "veg_type": d.veg_type,
              "jain_friendly": d.jain_friendly, "allergens": None if d.allergens is None else list(d.allergens)} for d, q in ev.lines]
    limit = ev.budget
    return {
        "cart_id": cart.id if cart else None,
        "restaurant": {"id": ev.restaurant.id, "name": ev.restaurant.name} if ev.restaurant else None,
        "items": items, "subtotal": float(ev.price.subtotal),
        "charges": [{"code": c.code, "label": c.label, "amount": float(c.amount)} for c in ev.price.charges],
        "total": float(ev.price.total),
        "budget": {"limit": float(limit) if limit is not None else None,
                   "remaining": float(limit - ev.price.total) if limit is not None else None,
                   "within_budget": ev.within_budget},
        "requires_high_value_ack": rules.exceeds_high_value(ev.price.total, s.high_value_threshold),
        "high_value_threshold": float(s.high_value_threshold),
        "eta_minutes": ev.eta_minutes, "eta_note": eta_mod.ETA_NOTE, "eta_location_source": ev.eta_source,
        "issues": ev.issues, "version": cart.version if cart else 0,
    }


def _bump(cart: Cart) -> None:
    cart.version = (cart.version or 1) + 1


def set_quantity(session: Session, ctx: UserContext, dish_id: str, quantity: int, *, mode: str = "add",
                 budget: float | None = None, now: datetime | None = None) -> dict[str, Any]:
    """mode='add' adds ``quantity`` to the current amount; mode='set' sets it (0 removes)."""
    s = get_settings()
    if mode not in {"add", "set"}:
        raise validation_error("mode must be 'add' or 'set'")
    if not isinstance(quantity, int) or isinstance(quantity, bool):
        raise validation_error("quantity must be an integer")
    if quantity < 0 or (mode == "add" and quantity < 1):
        raise validation_error("quantity must be at least 1")
    if quantity > s.max_qty_per_dish:
        raise validation_error(f"quantity cannot exceed {s.max_qty_per_dish} per dish")

    cart = active_cart(session, ctx.user_id, create=True)
    assert cart is not None
    existing = next((i for i in cart.items if i.dish_id == dish_id), None)
    if mode == "set" and quantity == 0:
        if existing is None:
            raise not_found("Cart item", "CART_ITEM_NOT_FOUND")
        return remove_item(session, ctx, dish_id)

    dish = session.get(Dish, dish_id)
    if dish is None:
        raise not_found("Dish", "DISH_NOT_FOUND")
    new_qty = quantity if mode == "set" else (existing.quantity if existing else 0) + quantity
    if new_qty > s.max_qty_per_dish:
        raise validation_error(f"quantity cannot exceed {s.max_qty_per_dish} per dish")

    rest = session.get(Restaurant, dish.restaurant_id)
    problems = _dish_issues(ctx, dish, rest, now)
    if problems:
        first = problems[0]
        raise DomainError(first["code"], "; ".join(p["message"] for p in problems), 422,
                          {"dish_id": dish_id, "violations": problems})
    if cart.items and any(i.dish.restaurant_id != dish.restaurant_id for i in cart.items):
        raise DomainError("CART_RESTAURANT_MISMATCH",
                          "Your cart already has dishes from another restaurant. Clear it or order from one restaurant at a time.", 409)

    # Budget check against the prospective cart (explicit per-request budget wins over the default).
    lines = [(i.dish.price, i.quantity) for i in cart.items if i.dish_id != dish_id] + [(dish.price, new_qty)]
    total = pricing.compute_price(pricing.line_subtotal(lines), C.pricing_cfg(s)).total
    limit = rules.effective_budget(ctx.default_budget, Decimal(str(budget)) if budget is not None else None)
    if limit is not None and total > limit:
        raise DomainError("BUDGET_EXCEEDED", f"Adding this would make the total ₹{total}, which exceeds your budget of ₹{limit}. "
                          "Ask the customer before changing the budget.", 422,
                          {"total": float(total), "budget": float(limit)})

    if existing:
        existing.quantity = new_qty
    else:
        session.add(CartItem(cart_id=cart.id, dish_id=dish_id, quantity=new_qty))
    _bump(cart)
    session.flush()
    session.refresh(cart)
    return cart_view(session, ctx, budget, now)


def remove_item(session: Session, ctx: UserContext, dish_id: str) -> dict[str, Any]:
    cart = active_cart(session, ctx.user_id)
    item = next((i for i in (cart.items if cart else []) if i.dish_id == dish_id), None)
    if cart is None or item is None:
        raise not_found("Cart item", "CART_ITEM_NOT_FOUND")
    cart.items.remove(item)
    _bump(cart)
    session.flush()
    return cart_view(session, ctx)


def clear_cart(session: Session, ctx: UserContext) -> dict[str, Any]:
    cart = active_cart(session, ctx.user_id)
    if cart and cart.items:
        cart.items.clear()
        _bump(cart)
        session.flush()
    return cart_view(session, ctx)
