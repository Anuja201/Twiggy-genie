"""Restaurant search and menu retrieval. Unsafe dishes are filtered out in backend code."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.commerce import pricing, rules
from app.core.config import get_settings
from app.core.errors import not_found, validation_error
from app.models import Dish, Restaurant
from app.services import auth_service
from app.services.auth_service import UserContext
from app.services import common as C


def effective_diet(ctx: UserContext, requested: str | None) -> str:
    """A caller may narrow the profile diet (e.g. 'jain') but never widen it."""
    if requested is not None and requested not in rules.DIETS:
        raise validation_error(f"diet must be one of {', '.join(rules.DIETS)}")
    return rules.stricter_diet(ctx.diet, requested)


def effective_allergens(ctx: UserContext, extra: list[str] | None) -> frozenset[str]:
    """Profile allergens always apply; a caller can only add more."""
    try:
        return ctx.allergens | rules.normalize_allergens(extra or [])
    except rules.UnsupportedAllergen as exc:
        raise validation_error(f"Unsupported allergen {exc.raw!r}; supported: {', '.join(sorted(rules.ALLERGEN_VOCAB))}") from None


def _matches(text: str, terms: list[str]) -> bool:
    low = text.lower()
    return all(t in low for t in terms)


def search_restaurants(
    session: Session, ctx: UserContext, *, city: str | None = None, cuisine: str | None = None,
    diet: str | None = None, allergens: list[str] | None = None, budget: float | None = None,
    min_rating: float | None = None, max_price: float | None = None, max_eta_minutes: int | None = None,
    min_spice: int | None = None, max_spice: int | None = None, query: str | None = None,
    jain_only: bool = False, limit: int = 10, now: datetime | None = None,
) -> dict[str, Any]:
    s = get_settings()
    city = city or ctx.city
    if city not in auth_service.CITIES:
        raise validation_error(f"city must be one of {', '.join(auth_service.CITIES)}")
    diet_eff = effective_diet(ctx, "jain" if jain_only else diet)
    allergens_eff = effective_allergens(ctx, allergens)
    limit = max(1, min(int(limit or 10), 25))
    terms = [t for t in (query or "").lower().replace(",", " ").split() if t]

    address = auth_service.default_address(session, ctx.user_id)
    loc = C.user_location(city, address if address and address.city == city else None, s)
    cfg = C.pricing_cfg(s)
    notes: list[str] = []

    q = select(Restaurant).where(Restaurant.city == city)
    if cuisine:
        q = q.where(Restaurant.cuisine.ilike(cuisine))
    if min_rating is not None:
        q = q.where(Restaurant.rating >= min_rating)
    restaurants = session.scalars(q).all()

    ids = [r.id for r in restaurants]
    dishes_by_r: dict[str, list[Dish]] = {i: [] for i in ids}
    if ids:
        for d in session.scalars(select(Dish).where(Dish.restaurant_id.in_(ids), Dish.is_available.is_(True))):
            dishes_by_r[d.restaurant_id].append(d)

    results, closed_skipped, hidden_unsafe = [], 0, 0
    for r in restaurants:
        available, reason = C.restaurant_status(r, now, s)
        if not available:
            closed_skipped += 1
            continue
        travel, km, _src = C.travel_for(r, loc, s)
        matching: list[tuple[Dish, int | None, Decimal]] = []
        rest_text = f"{r.name} {r.cuisine}"
        for d in dishes_by_r[r.id]:
            verdict = rules.check_dish(rules.DishFacts.of(d), diet_eff, allergens_eff)
            if not verdict.ok:
                hidden_unsafe += 1
                continue
            if max_price is not None and float(d.price) > max_price:
                continue
            if min_spice is not None and (d.spice_level is None or d.spice_level < min_spice):
                continue
            if max_spice is not None and (d.spice_level is None or d.spice_level > max_spice):
                continue
            if terms and not _matches(f"{d.name} {rest_text}", terms):
                continue
            total = pricing.compute_price(d.price, cfg).total
            if budget is not None and total > Decimal(str(budget)):
                continue
            d_eta = None if travel is None or d.prep_minutes is None else d.prep_minutes + travel
            if max_eta_minutes is not None and (d_eta is None or d_eta > max_eta_minutes):
                continue
            matching.append((d, d_eta, total))
        has_dish_filter = any(x is not None for x in (max_price, budget, max_eta_minutes, min_spice, max_spice)) or terms or diet_eff != "nonveg" or allergens_eff
        if has_dish_filter and not matching:
            continue
        matching.sort(key=lambda t: (-(float(t[0].rating or 0)), float(t[0].price)))
        etas = [e for _, e, _ in matching if e is not None]
        results.append((r, km, travel, matching, min(etas) if etas else None))

    results.sort(key=lambda x: (-len(x[3]) if terms or max_price or budget else 0, -(float(x[0].rating or 0)), x[0].id))
    total_matches = len(results)
    out = []
    for r, km, _travel, matching, best_eta in results[:limit]:
        row = C.restaurant_view(r, km, True, None)
        row["eta_minutes"] = best_eta
        row["matching_dishes"] = [C.dish_view(d, e, t) for d, e, t in matching[:5]]
        out.append(row)
    if closed_skipped:
        notes.append(f"{closed_skipped} restaurant(s) in {city} were excluded because they are closed right now.")
    if hidden_unsafe:
        notes.append("Dishes that conflict with your diet or allergens were hidden.")
    if loc is None or (loc[2] == "city_centre_fallback"):
        notes.append("ETA uses the city centre as your location because no address coordinates are saved.")
    return {"restaurants": out, "total_matches": total_matches, "notes": notes,
            "applied": {"city": city, "diet": diet_eff, "allergens": sorted(allergens_eff)}}


def get_menu(session: Session, ctx: UserContext, restaurant_id: str, *, include_unsafe: bool = False,
             now: datetime | None = None) -> dict[str, Any]:
    s = get_settings()
    r = session.get(Restaurant, restaurant_id)
    if r is None:
        raise not_found("Restaurant", "RESTAURANT_NOT_FOUND")
    available, reason = C.restaurant_status(r, now, s)
    address = auth_service.default_address(session, ctx.user_id)
    loc = C.user_location(r.city, address if address and address.city == r.city else None, s)
    travel, km, _ = C.travel_for(r, loc, s)
    cfg = C.pricing_cfg(s)
    dishes = session.scalars(select(Dish).where(Dish.restaurant_id == r.id).order_by(Dish.id)).all()
    out, hidden = [], 0
    for d in dishes:
        verdict = rules.check_dish(rules.DishFacts.of(d), ctx.diet, ctx.allergens)
        if not verdict.ok and not include_unsafe:
            hidden += 1
            continue
        view = C.dish_view(d, None if travel is None or d.prep_minutes is None else d.prep_minutes + travel,
                           pricing.compute_price(d.price, cfg).total)
        view["suitable_for_you"] = verdict.ok
        if not verdict.ok:
            view["unsuitable_reasons"] = verdict.codes
        out.append(view)
    return {"restaurant": C.restaurant_view(r, km, available, reason), "dishes": out, "hidden_unsafe_count": hidden}
