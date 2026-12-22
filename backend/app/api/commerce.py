import asyncio
import json
from typing import Optional

import anyio
from fastapi import APIRouter, Depends, Header, Query
from sse_starlette.sse import EventSourceResponse
from sqlalchemy.orm import Session

from app.api.deps import current_ctx
from app.core.db import get_db, session_scope
from app.schemas.api import CancelIn, CartItemIn, PlaceOrderIn, PreviewIn
from app.services import auth_service, cart_service, catalog, order_service
from app.services.auth_service import UserContext
from app.commerce import lifecycle

router = APIRouter(prefix="/api", tags=["commerce"])


# --- Catalog ----------------------------------------------------------------------------
@router.get("/restaurants")
def restaurants(
    city: Optional[str] = None, cuisine: Optional[str] = None, diet: Optional[str] = None,
    min_rating: Optional[float] = Query(default=None, ge=0, le=5), max_price: Optional[float] = Query(default=None, ge=0),
    max_eta_minutes: Optional[int] = Query(default=None, ge=1, le=240), q: Optional[str] = None,
    min_spice: Optional[int] = Query(default=None, ge=0, le=5), max_spice: Optional[int] = Query(default=None, ge=0, le=5),
    jain_only: bool = False, limit: int = Query(default=10, ge=1, le=25),
    ctx: UserContext = Depends(current_ctx), db: Session = Depends(get_db),
):
    return catalog.search_restaurants(db, ctx, city=city, cuisine=cuisine, diet=diet, min_rating=min_rating,
                                      max_price=max_price, max_eta_minutes=max_eta_minutes, query=q, min_spice=min_spice,
                                      max_spice=max_spice, jain_only=jain_only, limit=limit)


@router.get("/restaurants/{restaurant_id}/menu")
def menu(restaurant_id: str, ctx: UserContext = Depends(current_ctx), db: Session = Depends(get_db)):
    return catalog.get_menu(db, ctx, restaurant_id)


# --- Cart ---------------------------------------------------------------------------------
@router.get("/cart")
def get_cart(ctx: UserContext = Depends(current_ctx), db: Session = Depends(get_db)):
    return cart_service.cart_view(db, ctx)


@router.post("/cart/items")
def put_cart_item(body: CartItemIn, ctx: UserContext = Depends(current_ctx), db: Session = Depends(get_db)):
    return cart_service.set_quantity(db, ctx, body.dish_id, body.quantity, mode=body.mode, budget=body.budget)


@router.delete("/cart/items/{dish_id}")
def delete_cart_item(dish_id: str, ctx: UserContext = Depends(current_ctx), db: Session = Depends(get_db)):
    return cart_service.remove_item(db, ctx, dish_id)


# --- Orders -------------------------------------------------------------------------------
@router.post("/orders/preview")
def preview(body: PreviewIn, ctx: UserContext = Depends(current_ctx), db: Session = Depends(get_db)):
    return order_service.preview_order(db, ctx, body.budget)


@router.post("/orders", status_code=201)
def place(body: PlaceOrderIn, ctx: UserContext = Depends(current_ctx), db: Session = Depends(get_db)):
    return order_service.place_order(db, ctx, body.confirmation_id, body.high_value_ack)


@router.get("/orders")
def orders(ctx: UserContext = Depends(current_ctx), db: Session = Depends(get_db)):
    return {"orders": order_service.list_orders(db, ctx)}


@router.get("/orders/{order_id}")
def order(order_id: str, ctx: UserContext = Depends(current_ctx), db: Session = Depends(get_db)):
    return order_service.get_order(db, ctx, order_id)


@router.post("/orders/{order_id}/cancel")
def cancel(order_id: str, body: CancelIn = CancelIn(), ctx: UserContext = Depends(current_ctx), db: Session = Depends(get_db)):
    return order_service.cancel_order(db, ctx, order_id, body.reason)


def _poll_status(user_id: str, order_id: str):
    with session_scope() as s:
        ctx = auth_service.context_for(s, user_id)
        v = order_service.get_order(s, ctx, order_id)
        return v["status"], v["history"][-1]["changed_at"] if v["history"] else None


@router.get("/orders/{order_id}/events")
async def order_events(order_id: str, ctx: UserContext = Depends(current_ctx)):
    """SSE: `status` events whenever the order changes (state is read from the DB), ends at a terminal status."""
    # Ownership is checked up-front so a foreign/unknown id yields a normal 404 error response.
    await anyio.to_thread.run_sync(_poll_status, ctx.user_id, order_id)

    async def gen():
        last = None
        idle = 0
        while True:
            status, at = await anyio.to_thread.run_sync(_poll_status, ctx.user_id, order_id)
            if status != last:
                last = status
                yield {"event": "status", "data": json.dumps({"order_id": order_id, "status": status, "at": at})}
                if status in lifecycle.TERMINAL:
                    return
                idle = 0
            else:
                idle += 1
                if idle % 5 == 0:
                    yield {"event": "heartbeat", "data": "{}"}
            await asyncio.sleep(1.0)

    return EventSourceResponse(gen())
