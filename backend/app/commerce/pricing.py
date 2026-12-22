"""Deterministic price calculation (Decimal, rupees)."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Sequence

TWO_PLACES = Decimal("0.01")


def money(value: Decimal | int | float | str) -> Decimal:
    return Decimal(str(value)).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class PricingConfig:
    delivery_fee: Decimal
    platform_fee: Decimal
    tax_rate: Decimal  # applied to the food subtotal


@dataclass(frozen=True)
class Charge:
    code: str
    label: str
    amount: Decimal


@dataclass(frozen=True)
class PriceBreakdown:
    subtotal: Decimal
    charges: tuple[Charge, ...]
    total: Decimal


def compute_price(subtotal: Decimal | int, cfg: PricingConfig) -> PriceBreakdown:
    subtotal = money(subtotal)
    charges: list[Charge] = []
    if subtotal > 0:
        if cfg.delivery_fee > 0:
            charges.append(Charge("DELIVERY_FEE", "Delivery fee", money(cfg.delivery_fee)))
        if cfg.platform_fee > 0:
            charges.append(Charge("PLATFORM_FEE", "Platform fee", money(cfg.platform_fee)))
        if cfg.tax_rate > 0:
            charges.append(Charge("TAX", f"GST ({cfg.tax_rate * 100:.0f}%)", money(subtotal * cfg.tax_rate)))
    total = money(subtotal + sum((c.amount for c in charges), Decimal("0")))
    return PriceBreakdown(subtotal=subtotal, charges=tuple(charges), total=total)


def line_subtotal(lines: Sequence[tuple[Decimal | int, int]]) -> Decimal:
    """Sum of unit_price * quantity."""
    return money(sum((Decimal(str(price)) * qty for price, qty in lines), Decimal("0")))
