"""Shared helpers: configuration adapters, availability, location and serialisation."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from app.commerce import eta, injection
from app.commerce.pricing import PricingConfig
from app.core.config import Settings, get_settings
from app.core.logging import get_logger
from app.models import Dish, Restaurant

try:
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
except ImportError:  # pragma: no cover
    ZoneInfo = None  # type: ignore

log = get_logger("common")


def pricing_cfg(s: Settings | None = None) -> PricingConfig:
    s = s or get_settings()
    return PricingConfig(s.delivery_fee, s.platform_fee, s.tax_rate)


def eta_cfg(s: Settings | None = None) -> eta.EtaConfig:
    s = s or get_settings()
    return eta.EtaConfig(s.travel_speed_kmph, s.road_factor, s.min_travel_minutes)


def city_centres(s: Settings | None = None) -> dict[str, tuple[float, float]]:
    """Built-in fallback centres, overridable with CITY_CENTRES_JSON='{"Pune":[18.52,73.85]}'."""
    s = s or get_settings()
    centres = dict(eta.CITY_CENTRES)
    if s.city_centres_json:
        try:
            configured = json.loads(s.city_centres_json)
            if not isinstance(configured, dict):
                raise ValueError("expected a JSON object")
            overrides: dict[str, tuple[float, float]] = {}
            for city, pair in configured.items():
                if not isinstance(city, str) or not isinstance(pair, (list, tuple)) or len(pair) != 2:
                    raise ValueError("each city centre must be a two-number array")
                overrides[city] = (float(pair[0]), float(pair[1]))
            centres.update(overrides)
        except (TypeError, ValueError, json.JSONDecodeError):
            log.warning("invalid CITY_CENTRES_JSON; using built-in city centres")
    return centres


def local_now(now: datetime | None = None, s: Settings | None = None) -> datetime:
    s = s or get_settings()
    now = now or datetime.now(timezone.utc)
    try:
        return now.astimezone(ZoneInfo(s.business_timezone))
    except Exception:  # tz database missing: fall back to IST fixed offset
        return now.astimezone(timezone(timedelta(hours=5, minutes=30)))


def restaurant_status(r: Restaurant, now: datetime | None = None, s: Settings | None = None) -> tuple[bool, str | None]:
    """(is_available, reason). Checks the dataset flag AND the operating hours (incl. overnight)."""
    s = s or get_settings()
    if not r.is_open:
        return False, "Restaurant is closed (marked closed in the dataset)."
    if s.enforce_open_hours and r.open_hours:
        local = local_now(now, s)
        inside = eta.within_open_hours(r.open_hours, local.hour * 60 + local.minute)
        if inside is False:
            return False, f"Restaurant is outside its operating hours ({r.open_hours}, {s.business_timezone})."
        # inside is None => malformed hours: the dataset flag alone decides.
    return True, None


def user_location(city: str, address: Any | None, s: Settings | None = None) -> tuple[float, float, str] | None:
    centres = city_centres(s)
    if address is not None and address.lat is not None and address.lng is not None:
        return address.lat, address.lng, "address"
    c = address.city if address is not None else city
    if c in centres:
        return centres[c][0], centres[c][1], "city_centre_fallback"
    return None


def travel_for(r: Restaurant, loc: tuple[float, float, str] | None, s: Settings | None = None) -> tuple[int | None, float | None, str]:
    """(travel_minutes, distance_km, location_source). Unknown location => (None, None, 'unknown')."""
    if loc is None or r.lat is None or r.lng is None:
        return None, None, "unknown"
    km = eta.haversine_km(loc[0], loc[1], r.lat, r.lng)
    return eta.travel_minutes(km, eta_cfg(s)), round(km, 2), loc[2]


def f(value: Decimal | float | None) -> float | None:
    return None if value is None else float(value)


def dish_view(d: Dish, eta_min: int | None = None, est_total: Decimal | None = None) -> dict[str, Any]:
    return {"id": d.id, "restaurant_id": d.restaurant_id, "name": d.name, "price": f(d.price), "veg_type": d.veg_type,
            "jain_friendly": d.jain_friendly, "spice_level": d.spice_level,
            "allergens": None if d.allergens is None else list(d.allergens),  # None = unknown
            "prep_minutes": d.prep_minutes, "rating": f(d.rating), "is_available": bool(d.is_available),
            "eta_minutes": eta_min, "estimated_total_for_one": f(est_total)}


def restaurant_view(r: Restaurant, distance_km: float | None, available: bool, reason: str | None) -> dict[str, Any]:
    """Description is withheld when flagged as a prompt injection (it is untrusted data)."""
    flagged = r.description_flagged or injection.is_suspicious(r.description)
    return {"id": r.id, "name": r.name, "city": r.city, "cuisine": r.cuisine, "rating": f(r.rating),
            "price_band": r.price_band, "is_open": available, "open_hours": r.open_hours,
            "closed_reason": reason, "description": None if flagged else r.description,
            "description_withheld": flagged, "distance_km": distance_km, "eta_note": eta.ETA_NOTE}
