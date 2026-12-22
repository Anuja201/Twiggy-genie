"""Typed output schemas for the eight MCP tools (they become each tool's outputSchema)."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class _Out(BaseModel):
    model_config = ConfigDict(extra="allow")


class SearchRestaurantsResult(_Out):
    restaurants: list[dict[str, Any]] = Field(description="Matching OPEN restaurants with `matching_dishes` already filtered for the user's diet/allergens.")
    total_matches: int
    notes: list[str] = []
    applied: dict[str, Any] = Field(default_factory=dict, description="The diet/allergen/city filters actually applied (backend-enforced).")


class MenuResult(_Out):
    restaurant: dict[str, Any]
    dishes: list[dict[str, Any]] = Field(description="Dishes safe for this user. `allergens` null means UNKNOWN.")
    hidden_unsafe_count: int


class CartResult(_Out):
    cart_id: str | None
    restaurant: dict[str, Any] | None
    items: list[dict[str, Any]]
    subtotal: float
    charges: list[dict[str, Any]]
    total: float
    budget: dict[str, Any]
    requires_high_value_ack: bool
    high_value_threshold: float
    eta_minutes: int | None
    eta_note: str
    issues: list[dict[str, Any]]
    version: int


class AddToCartResult(_Out):
    added: dict[str, Any]
    cart: CartResult


class PreviewResult(_Out):
    confirmation_id: str
    expires_at: str
    expires_in_seconds: int
    restaurant: dict[str, Any]
    items: list[dict[str, Any]]
    subtotal: float
    charges: list[dict[str, Any]]
    total: float
    delivery_address: dict[str, Any]
    eta_minutes: int
    eta_note: str
    requires_high_value_ack: bool
    high_value_threshold: float
    next_step: str


class OrderResult(_Out):
    id: str
    status: str
    restaurant: dict[str, Any]
    items: list[dict[str, Any]]
    subtotal: float
    charges: list[dict[str, Any]]
    total: float
    eta_minutes: int
    eta_note: str
    estimated_delivery_at: str | None
    placed_at: str | None
    delivery_address: dict[str, Any]
    history: list[dict[str, Any]]
    can_cancel: bool
    cancellation_policy: str


class CancelResult(_Out):
    cancelled: bool
    order: OrderResult
