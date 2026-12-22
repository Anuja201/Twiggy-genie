"""Order preview, confirmation, placement, tracking, cancellation and the status simulator.

Confirmation IDs are generated and validated here, in backend code, never by the LLM:
secure random, bound to one user and one cart version, expiring, and consumable exactly once
via a conditional UPDATE inside the placing transaction.
"""
from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.commerce import eta as eta_mod
from app.commerce import lifecycle, pricing, rules
from app.core.config import get_settings
from app.core.errors import DomainError, not_found, validation_error
from app.models import Cart, Order, OrderConfirmation, OrderItem, OrderStatusHistory, utcnow
from app.services import auth_service
from app.services import cart_service as carts
from app.services import common as C
from app.services.auth_service import UserContext


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def iso(dt: datetime | None) -> str | None:
    return None if dt is None else _aware(dt).isoformat()


def _snapshot(ev: carts.CartEval, address: dict, budget: Decimal | None) -> dict[str, Any]:
    assert ev.restaurant is not None
    return {
        "restaurant": {"id": ev.restaurant.id, "name": ev.restaurant.name},
        "items": [{"dish_id": d.id, "name": d.name, "quantity": q, "unit_price": str(d.price),
                   "line_total": str(pricing.money(d.price * q))} for d, q in ev.lines],
        "subtotal": str(ev.price.subtotal),
        "charges": [{"code": c.code, "label": c.label, "amount": str(c.amount)} for c in ev.price.charges],
        "total": str(ev.price.total), "delivery_address": address, "eta_minutes": ev.eta_minutes,
        "budget": str(budget) if budget is not None else None,
    }


def _address_snapshot(session: Session, ctx: UserContext) -> dict:
    a = auth_service.default_address(session, ctx.user_id)
    if a is None:
        raise DomainError("NO_DELIVERY_ADDRESS", "Add a delivery address to your profile before ordering.", 422)
    return {"label": a.label, "line1": a.line1, "city": a.city}


def _preview_dict(conf: OrderConfirmation) -> dict[str, Any]:
    snap = conf.cart_snapshot
    s = get_settings()
    return {
        "confirmation_id": conf.confirmation_id, "expires_at": iso(conf.expires_at),
        "expires_in_seconds": s.order_confirmation_ttl_seconds,
        "restaurant": snap["restaurant"],
        "items": [{"dish_id": i["dish_id"], "name": i["name"], "quantity": i["quantity"],
                   "unit_price": float(i["unit_price"]), "line_total": float(i["line_total"])} for i in snap["items"]],
        "subtotal": float(snap["subtotal"]),
        "charges": [{"code": c["code"], "label": c["label"], "amount": float(c["amount"])} for c in snap["charges"]],
        "total": float(snap["total"]), "delivery_address": snap["delivery_address"],
        "eta_minutes": snap["eta_minutes"], "eta_note": eta_mod.ETA_NOTE,
        "budget": float(snap["budget"]) if snap.get("budget") else None,
        "requires_high_value_ack": conf.requires_high_value_ack, "high_value_threshold": float(s.high_value_threshold),
        "next_step": ("Ask the customer to confirm. This order total is above ₹%s, so an additional explicit "
                      "acknowledgement (high_value_ack=true) is required." % s.high_value_threshold
                      if conf.requires_high_value_ack else "Ask the customer to explicitly confirm this exact preview."),
    }


def _require_valid_cart(ev: carts.CartEval) -> None:
    if ev.cart is None or not ev.lines:
        raise DomainError("CART_EMPTY", "Your cart is empty. Add dishes before previewing an order.", 422)
    if ev.issues:
        first = ev.issues[0]
        raise DomainError(first["code"], "; ".join(i["message"] for i in ev.issues), 422, {"violations": ev.issues})
    if ev.eta_minutes is None:
        raise DomainError("ETA_UNAVAILABLE", "Cannot estimate delivery time without a delivery location.", 422)


def preview_order(session: Session, ctx: UserContext, budget: float | None = None, now: datetime | None = None) -> dict[str, Any]:
    s = get_settings()
    cart = carts.active_cart(session, ctx.user_id)
    ev = carts.evaluate(session, ctx, cart, budget, now)
    _require_valid_cart(ev)
    assert cart is not None and ev.restaurant is not None
    address = _address_snapshot(session, ctx)
    # Any earlier pending confirmation for this user is superseded (one live preview at a time).
    session.execute(update(OrderConfirmation).where(
        OrderConfirmation.user_id == ctx.user_id, OrderConfirmation.status == "PENDING").values(status="INVALIDATED"))
    conf = OrderConfirmation(
        confirmation_id="cnf_" + secrets.token_urlsafe(24), user_id=ctx.user_id, cart_id=cart.id,
        cart_version=cart.version, cart_snapshot=_snapshot(ev, address, ev.budget), total_amount=ev.price.total,
        requires_high_value_ack=rules.exceeds_high_value(ev.price.total, s.high_value_threshold),
        expires_at=utcnow() + timedelta(seconds=s.order_confirmation_ttl_seconds))
    session.add(conf)
    session.flush()
    return _preview_dict(conf)


def _reject(session: Session, conf: OrderConfirmation | None, code: str, message: str, invalidate: bool = False) -> None:
    if invalidate and conf is not None and conf.status == "PENDING":
        conf.status = "INVALIDATED"
        session.commit()  # persist the invalidation even though the request fails
    raise DomainError(code, message, 409 if code != "CONFIRMATION_INVALID" else 422)


def place_order(session: Session, ctx: UserContext, confirmation_id: str | None, high_value_ack: bool = False,
                now: datetime | None = None) -> dict[str, Any]:
    if not confirmation_id or not isinstance(confirmation_id, str):
        raise DomainError("CONFIRMATION_REQUIRED", "A confirmation_id from preview_order is required to place an order.", 422)
    conf = session.scalar(select(OrderConfirmation).where(OrderConfirmation.confirmation_id == confirmation_id))
    # Unknown id and someone else's id are indistinguishable to the caller.
    if conf is None or conf.user_id != ctx.user_id:
        _reject(session, None, "CONFIRMATION_INVALID", "Unknown or invalid confirmation_id. Generate a new preview.")
    if conf.status == "CONSUMED":
        _reject(session, conf, "CONFIRMATION_ALREADY_USED", "This confirmation was already used to place an order.")
    if conf.status == "INVALIDATED":
        _reject(session, conf, "CONFIRMATION_INVALIDATED", "This preview is no longer valid (cart or prices changed). Generate a new preview.")
    current = now or datetime.now(timezone.utc)
    if _aware(conf.expires_at) <= current:
        _reject(session, conf, "CONFIRMATION_EXPIRED", "This confirmation has expired. Generate a new preview.", invalidate=True)
    if conf.requires_high_value_ack and not high_value_ack:
        raise DomainError("HIGH_VALUE_ACK_REQUIRED",
                          f"Orders above ₹{get_settings().high_value_threshold} need an additional explicit confirmation "
                          "(high_value_ack=true) from the customer.", 422)

    cart = session.get(Cart, conf.cart_id)
    if cart is None or cart.user_id != ctx.user_id or cart.status != "ACTIVE" or cart.version != conf.cart_version:
        _reject(session, conf, "CART_CHANGED", "Your cart changed after the preview. Generate a new preview.", invalidate=True)
    snap = conf.cart_snapshot
    budget = Decimal(snap["budget"]) if snap.get("budget") else None
    ev = carts.evaluate(session, ctx, cart, budget, now)
    if ev.issues:  # restaurant closed / dish unavailable / diet / allergen / budget re-validated here
        first = ev.issues[0]
        _reject(session, conf, first["code"], "; ".join(i["message"] for i in ev.issues), invalidate=True)
    live = [(d.id, q, str(d.price)) for d, q in ev.lines]
    saved = [(i["dish_id"], i["quantity"], i["unit_price"]) for i in snap["items"]]
    assert ev.restaurant is not None and ev.eta_minutes is not None
    if sorted(live) != sorted(saved) or ev.price.total != Decimal(snap["total"]):
        _reject(session, conf, "PRICE_CHANGED", "Prices changed after the preview. Generate a new preview.", invalidate=True)

    # Atomic one-time consumption: only one concurrent transaction can flip PENDING -> CONSUMED.
    res = session.execute(update(OrderConfirmation).where(
        OrderConfirmation.id == conf.id, OrderConfirmation.user_id == ctx.user_id,
        OrderConfirmation.status == "PENDING", OrderConfirmation.expires_at > current.replace(tzinfo=None)
        if _naive_db(session) else OrderConfirmation.expires_at > current)
        .values(status="CONSUMED", consumed_at=current))
    if res.rowcount != 1:
        session.rollback()
        raise DomainError("CONFIRMATION_ALREADY_USED", "This confirmation was already used or is no longer valid.", 409)

    order = Order(user_id=ctx.user_id, restaurant_id=ev.restaurant.id, confirmation_id=conf.id, status=lifecycle.PLACED,
                  subtotal=ev.price.subtotal, charges=[{"code": c.code, "label": c.label, "amount": str(c.amount)} for c in ev.price.charges],
                  total=ev.price.total, delivery_address=snap["delivery_address"], eta_minutes=int(ev.eta_minutes),
                  placed_at=current, status_changed_at=current)
    order.items = [OrderItem(dish_id=d.id, name=d.name, unit_price=d.price, quantity=q, veg_type=d.veg_type,
                             allergens=None if d.allergens is None else list(d.allergens)) for d, q in ev.lines]
    order.history = [OrderStatusHistory(from_status=None, to_status=lifecycle.PLACED, changed_at=current, source="system")]
    session.add(order)
    cart.status = "CHECKED_OUT"
    cart.version += 1
    try:
        session.flush()
    except IntegrityError:  # unique(orders.confirmation_id) is the last line of defence against duplicates
        session.rollback()
        raise DomainError("CONFIRMATION_ALREADY_USED", "This confirmation was already used.", 409) from None
    return order_view(order)


def _naive_db(session: Session) -> bool:
    """SQLite stores naive datetimes; compare accordingly."""
    return session.get_bind().dialect.name == "sqlite"


# --- Views --------------------------------------------------------------------------------
def order_view(o: Order) -> dict[str, Any]:
    est = _aware(o.placed_at) + timedelta(minutes=o.eta_minutes)
    return {
        "id": o.id, "status": o.status, "restaurant": {"id": o.restaurant_id, "name": o.restaurant.name},
        "items": [{"dish_id": i.dish_id, "name": i.name, "quantity": i.quantity, "unit_price": float(i.unit_price),
                   "line_total": float(pricing.money(i.unit_price * i.quantity))} for i in o.items],
        "subtotal": float(o.subtotal),
        "charges": [{"code": c["code"], "label": c["label"], "amount": float(c["amount"])} for c in o.charges],
        "total": float(o.total), "eta_minutes": o.eta_minutes, "eta_note": eta_mod.ETA_NOTE,
        "estimated_delivery_at": iso(est), "placed_at": iso(o.placed_at), "delivery_address": o.delivery_address,
        "history": [{"from_status": h.from_status, "to_status": h.to_status, "changed_at": iso(h.changed_at)} for h in o.history],
        "can_cancel": lifecycle.is_cancellable(o.status),
        "cancellation_policy": "Orders can be cancelled while PLACED or ACCEPTED, before the restaurant starts PREPARING.",
    }


def _owned(session: Session, ctx: UserContext, order_id: str) -> Order:
    o = session.get(Order, order_id)
    if o is None or o.user_id != ctx.user_id:
        raise not_found("Order", "ORDER_NOT_FOUND")  # identical for missing and foreign orders
    return o


def get_order(session: Session, ctx: UserContext, order_id: str) -> dict[str, Any]:
    return order_view(_owned(session, ctx, order_id))


def list_orders(session: Session, ctx: UserContext) -> list[dict[str, Any]]:
    rows = session.scalars(select(Order).where(Order.user_id == ctx.user_id).order_by(Order.placed_at.desc())).all()
    return [order_view(o) for o in rows]


def latest_order_id(session: Session, ctx: UserContext) -> str | None:
    return session.scalar(select(Order.id).where(Order.user_id == ctx.user_id).order_by(Order.placed_at.desc()).limit(1))


def _transition(session: Session, order: Order, new: str, source: str, now: datetime | None = None) -> bool:
    """Compare-and-set status change. Returns False if another worker already moved the order."""
    old = order.status
    lifecycle.assert_transition(old, new)
    now = now or datetime.now(timezone.utc)
    res = session.execute(update(Order).where(Order.id == order.id, Order.status == old)
                          .values(status=new, status_changed_at=now))
    if res.rowcount != 1:
        return False
    session.add(OrderStatusHistory(order_id=order.id, from_status=old, to_status=new, changed_at=now, source=source))
    session.flush()
    session.refresh(order)
    return True


def cancel_order(session: Session, ctx: UserContext, order_id: str, reason: str | None = None) -> dict[str, Any]:
    order = _owned(session, ctx, order_id)
    if not lifecycle.is_cancellable(order.status):
        raise DomainError("ORDER_NOT_CANCELLABLE",
                          f"Order is {order.status} and can no longer be cancelled. Cancellation is only possible while PLACED or ACCEPTED.", 409,
                          {"status": order.status})
    if not _transition(session, order, lifecycle.CANCELLED, "user"):
        session.refresh(order)
        raise DomainError("ORDER_NOT_CANCELLABLE", f"Order moved to {order.status} before it could be cancelled.", 409, {"status": order.status})
    return order_view(order)


# --- Simulator ----------------------------------------------------------------------------
def advance_orders(session: Session, interval_seconds: float, now: datetime | None = None) -> int:
    """Advance every non-terminal order whose current status is older than ``interval_seconds``.
    State lives in the database, so a restart never loses progress."""
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(seconds=interval_seconds)
    moved = 0
    pending = session.scalars(select(Order).where(Order.status.notin_(list(lifecycle.TERMINAL)))).all()
    for o in pending:
        if _aware(o.status_changed_at) <= cutoff:
            nxt = lifecycle.next_status(o.status)
            if nxt and _transition(session, o, nxt, "simulator", now):
                moved += 1
    return moved
