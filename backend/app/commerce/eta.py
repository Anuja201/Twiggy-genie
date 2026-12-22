"""Delivery ETA = dish preparation time + estimated travel time (deterministic model).

Travel time = ceil(great-circle distance * road_factor / speed) with a minimum. No external
Maps API is required. The result is always an *estimate*, never a delivery guarantee.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

ETA_NOTE = "Estimated time (preparation + travel); not a guaranteed delivery time."

# Approximate city-centre coordinates, used ONLY when the customer's address has no
# coordinates. These are configuration assumptions, not dataset values.
CITY_CENTRES: dict[str, tuple[float, float]] = {
    "Bengaluru": (12.9716, 77.5946),
    "Mumbai": (19.0760, 72.8777),
    "Delhi": (28.6139, 77.2090),
    "Hyderabad": (17.3850, 78.4867),
    "Chennai": (13.0827, 80.2707),
    "Pune": (18.5204, 73.8567),
}


@dataclass(frozen=True)
class EtaConfig:
    speed_kmph: float = 20.0
    road_factor: float = 1.3
    min_travel_minutes: int = 5


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    radius = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = p2 - p1
    dlmb = math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))


def travel_minutes(distance_km: float, cfg: EtaConfig) -> int:
    if distance_km < 0 or cfg.speed_kmph <= 0:
        raise ValueError("invalid distance or speed")
    minutes = math.ceil(distance_km * cfg.road_factor / cfg.speed_kmph * 60)
    return max(cfg.min_travel_minutes, minutes)


def eta_minutes(prep_minutes: int | None, travel: int | None) -> int | None:
    """None when either component is unknown (never invent a number)."""
    if prep_minutes is None or travel is None or prep_minutes < 0 or travel < 0:
        return None
    return int(prep_minutes) + int(travel)


def resolve_location(
    address_lat: float | None, address_lng: float | None, city: str | None
) -> tuple[float, float, str] | None:
    """Return (lat, lng, source) where source is 'address' or 'city_centre_fallback'."""
    if address_lat is not None and address_lng is not None:
        return address_lat, address_lng, "address"
    if city in CITY_CENTRES:
        lat, lng = CITY_CENTRES[city]
        return lat, lng, "city_centre_fallback"
    return None


def parse_open_hours(text: str) -> tuple[int, int] | None:
    """'18:00-02:00' -> (1080, 120) minutes after midnight; None if malformed."""
    try:
        start, end = text.split("-")
        sh, sm = (int(x) for x in start.split(":"))
        eh, em = (int(x) for x in end.split(":"))
    except (ValueError, AttributeError):
        return None
    if not (0 <= sh < 24 and 0 <= eh < 24 and 0 <= sm < 60 and 0 <= em < 60):
        return None
    return sh * 60 + sm, eh * 60 + em


def within_open_hours(open_hours: str, minute_of_day: int) -> bool | None:
    """True/False, or None when the hours string cannot be parsed. Handles overnight spans."""
    parsed = parse_open_hours(open_hours)
    if parsed is None:
        return None
    start, end = parsed
    if start <= end:
        return start <= minute_of_day < end
    return minute_of_day >= start or minute_of_day < end
