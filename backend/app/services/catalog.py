"""Restaurant search and menu retrieval. Unsafe dishes are filtered out in backend code."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal
import time
from typing import Any

from sqlalchemy import and_, false, or_, select
from sqlalchemy.orm import Session

from app.commerce import pricing, rules
from app.core.config import get_settings
from app.core.errors import not_found, validation_error
from app.core.logging import get_logger
from app.models import Dish, Restaurant
from app.services import auth_service
from app.services.auth_service import UserContext
from app.services import common as C

log = get_logger("catalog")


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


def _like_contains(term: str) -> str:
    escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def search_restaurants(
    session: Session, ctx: UserContext, *, city: str | None = None, cuisine: str | None = None,
    diet: str | None = None, allergens: list[str] | None = None, budget: float | None = None,
    min_rating: float | None = None, max_price: float | None = None, max_eta_minutes: int | None = None,
    min_spice: int | None = None, max_spice: int | None = None, query: str | None = None,
    jain_only: bool = False, limit: int = 10, now: datetime | None = None,
) -> dict[str, Any]:
    started = time.perf_counter()
    s = get_settings()
    requested_city = city
    city = city or ctx.city
    if city not in auth_service.CITIES:
        raise validation_error(f"city must be one of {', '.join(auth_service.CITIES)}")
    diet_eff = effective_diet(ctx, "jain" if jain_only else diet)
    allergens_eff = effective_allergens(ctx, allergens)
    limit = max(1, min(int(limit or 10), 25))
    terms = [t for t in (query or "").lower().replace(",", " ").split() if t]
    log.info("restaurant search started", extra={
        "search_arguments": {
            "city_supplied": requested_city is not None,
            "cuisine": cuisine,
            "diet_filter_supplied": diet is not None or jain_only,
            "budget_supplied": budget is not None,
            "min_rating": min_rating,
            "max_price_supplied": max_price is not None,
            "max_eta_minutes": max_eta_minutes,
            "min_spice": min_spice,
            "max_spice": max_spice,
            "keyword_count": len(terms),
            "limit": limit,
        },
        "normalized_search_filters": {
            "city_source": "explicit" if requested_city is not None else "saved_profile",
            "effective_diet": diet_eff,
            "diet_filter_enforced": diet is not None or jain_only or diet_eff != "nonveg",
            "diet_filter_restrictive": diet_eff != "nonveg",
            "allergen_filter_count": len(allergens_eff),
            "keyword_count": len(terms),
        },
    })

    address = auth_service.default_address(session, ctx.user_id)
    loc = C.user_location(city, address if address and address.city == city else None, s)
    cfg = C.pricing_cfg(s)
    notes: list[str] = []

    q = select(Restaurant).where(Restaurant.city == city)
    if cuisine:
        # Cuisine labels in the dataset are more specific than common requests
        # (e.g. "Indian" should also match "North Indian").
        escaped_cuisine = cuisine.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        q = q.where(Restaurant.cuisine.ilike(f"%{escaped_cuisine}%", escape="\\"))
    if min_rating is not None:
        q = q.where(Restaurant.rating >= min_rating)
    restaurants = session.scalars(q).all()
    eligible: list[tuple[Restaurant, int | None, float | None]] = []
    closed_skipped = 0
    for r in restaurants:
        available, reason = C.restaurant_status(r, now, s)
        if not available:
            closed_skipped += 1
            continue
        travel, km, _src = C.travel_for(r, loc, s)
        eligible.append((r, travel, km))

    ids = [r.id for r, _travel, _km in eligible]
    has_sql_filters = (any(x is not None for x in (max_price, budget, max_eta_minutes, min_spice, max_spice))
                       or bool(terms) or diet_eff != "nonveg" or bool(allergens_eff))
    unsafe_ids: set[str] = set()
    hidden_unsafe = 0
    dishes_by_r: dict[str, list[Dish]] = {restaurant_id: [] for restaurant_id in ids}
    if ids and has_sql_filters:
        # Read only the fields needed for the safety count, then load full ORM rows only
        # for dishes that can satisfy ordinary price, spice, keyword and ETA filters.
        safety_rows = session.execute(
            select(Dish.id, Dish.veg_type, Dish.jain_friendly, Dish.allergens)
            .where(Dish.restaurant_id.in_(ids), Dish.is_available.is_(True))
        )
        for dish_id, veg_type, jain_friendly, dish_allergens in safety_rows:
            facts = rules.DishFacts(dish_id, "", veg_type, jain_friendly,
                                    None if dish_allergens is None else tuple(str(a) for a in dish_allergens))
            if not rules.check_dish(facts, diet_eff, allergens_eff).ok:
                unsafe_ids.add(dish_id)
        hidden_unsafe = len(unsafe_ids)

        conditions = [Dish.restaurant_id.in_(ids), Dish.is_available.is_(True)]
        if diet_eff == "veg":
            conditions.append(Dish.veg_type == "veg")
        elif diet_eff == "jain":
            conditions.extend((Dish.veg_type == "veg", Dish.jain_friendly.is_(True)))
        elif diet_eff == "eggetarian":
            conditions.append(Dish.veg_type.in_(("veg", "egg")))
        else:
            conditions.append(Dish.veg_type.in_(rules.VEG_TYPES))
        if unsafe_ids:
            conditions.append(Dish.id.not_in(unsafe_ids))
        if max_price is not None:
            conditions.append(Dish.price <= max_price)
        if budget is not None:
            # Charges are non-negative, so a dish above the total budget cannot pass.
            conditions.append(Dish.price <= Decimal(str(budget)))
        if min_spice is not None:
            conditions.append(Dish.spice_level >= min_spice)
        if max_spice is not None:
            conditions.append(Dish.spice_level <= max_spice)
        if terms:
            for term in terms:
                pattern = _like_contains(term)
                conditions.append(or_(Dish.name.ilike(pattern, escape="\\"),
                                      Restaurant.name.ilike(pattern, escape="\\"),
                                      Restaurant.cuisine.ilike(pattern, escape="\\")))
        if max_eta_minutes is not None:
            eta_options = [and_(Dish.restaurant_id == restaurant.id,
                                Dish.prep_minutes.is_not(None),
                                Dish.prep_minutes <= max_eta_minutes - travel)
                           for restaurant, travel, _km in eligible if travel is not None and travel <= max_eta_minutes]
            conditions.append(or_(*eta_options) if eta_options else false())
        dish_query = select(Dish).join(Restaurant, Restaurant.id == Dish.restaurant_id).where(*conditions)
        for d in session.scalars(dish_query):
            dishes_by_r[d.restaurant_id].append(d)
    elif ids:
        for d in session.scalars(select(Dish).where(Dish.restaurant_id.in_(ids), Dish.is_available.is_(True))):
            dishes_by_r[d.restaurant_id].append(d)

    results = []
    for r, travel, km in eligible:
        matching: list[tuple[Dish, int | None, Decimal]] = []
        rest_text = f"{r.name} {r.cuisine}"
        for d in dishes_by_r[r.id]:
            verdict = rules.check_dish(rules.DishFacts.of(d), diet_eff, allergens_eff)
            if not verdict.ok:
                if d.id not in unsafe_ids:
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
    sample = [{"id": row["id"], "name": row["name"], "city": row["city"], "rating": row["rating"],
               "matching_dish_count": len(row["matching_dishes"])} for row in out[:3]]
    log.info("restaurant search completed", extra={
        "database_result_count": total_matches,
        "returned_count": len(out),
        "sample_restaurants": sample,
        "search_duration_ms": round((time.perf_counter() - started) * 1000, 2),
    })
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
