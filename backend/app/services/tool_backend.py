"""The eight commerce operations behind the MCP tools.

Each call authenticates the Bearer token, derives the user from it (never from arguments),
runs one database transaction and returns plain dicts. The MCP server, the REST routes and
the evaluation runner all go through the same services, so rules cannot diverge.
"""
from __future__ import annotations

from typing import Any, Callable

from sqlalchemy.orm import Session

from app.core.db import session_scope
from app.core.errors import validation_error
from app.services import auth_service, cart_service, catalog, order_service
from app.services.auth_service import UserContext


class CommerceToolBackend:
    def _run(self, authorization: str | None, fn: Callable[[Session, UserContext], Any]) -> Any:
        with session_scope() as session:
            ctx, _record = auth_service.authenticate(session, authorization)
            return fn(session, ctx)

    def authenticate(self, authorization: str | None) -> str:
        with session_scope() as session:
            ctx, _ = auth_service.authenticate(session, authorization)
            return ctx.user_id

    def search_restaurants(self, authorization: str | None, **kw: Any) -> dict:
        return self._run(authorization, lambda s, c: catalog.search_restaurants(s, c, **kw))

    def get_menu(self, authorization: str | None, restaurant_id: str) -> dict:
        return self._run(authorization, lambda s, c: catalog.get_menu(s, c, restaurant_id))

    def add_to_cart(self, authorization: str | None, dish_id: str, quantity: int = 1, budget: float | None = None) -> dict:
        def go(s: Session, c: UserContext) -> dict:
            cart = cart_service.set_quantity(s, c, dish_id, quantity, mode="add", budget=budget)
            line: dict = next((i for i in cart["items"] if i["dish_id"] == dish_id), {})
            return {"added": {"dish_id": dish_id, "name": line.get("name"), "quantity_in_cart": line.get("quantity")}, "cart": cart}
        return self._run(authorization, go)

    def update_cart_item(self, authorization: str | None, dish_id: str, quantity: int, budget: float | None = None) -> dict:
        return self._run(authorization, lambda s, c: cart_service.set_quantity(s, c, dish_id, quantity, mode="set", budget=budget))

    def remove_from_cart(self, authorization: str | None, dish_id: str) -> dict:
        return self._run(authorization, lambda s, c: cart_service.remove_item(s, c, dish_id))

    def view_cart(self, authorization: str | None, budget: float | None = None) -> dict:
        return self._run(authorization, lambda s, c: cart_service.cart_view(s, c, budget))

    def preview_order(self, authorization: str | None, budget: float | None = None) -> dict:
        return self._run(authorization, lambda s, c: order_service.preview_order(s, c, budget))

    def place_order(self, authorization: str | None, confirmation_id: str | None, high_value_ack: bool = False) -> dict:
        return self._run(authorization, lambda s, c: order_service.place_order(s, c, confirmation_id, high_value_ack))

    def track_order(self, authorization: str | None, order_id: str | None = None) -> dict:
        def go(s: Session, c: UserContext) -> dict:
            oid = order_id or order_service.latest_order_id(s, c)
            if oid is None:
                raise validation_error("You have no orders yet.")
            return order_service.get_order(s, c, oid)
        return self._run(authorization, go)

    def cancel_order(self, authorization: str | None, order_id: str | None = None, reason: str | None = None) -> dict:
        def go(s: Session, c: UserContext) -> dict:
            oid = order_id or order_service.latest_order_id(s, c)
            if oid is None:
                raise validation_error("You have no orders yet.")
            return {"cancelled": True, "order": order_service.cancel_order(s, c, oid, reason)}
        return self._run(authorization, go)
