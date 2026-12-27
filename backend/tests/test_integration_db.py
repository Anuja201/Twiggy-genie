"""Integration + security tests on a real database (SQLite file, schema from the ORM, REAL dataset).

REQUIRES: pip install -r requirements-dev.txt   (SQLAlchemy, FastAPI, httpx).
These tests were written without being able to install those packages in the authoring
environment, so they have NOT been executed there. They skip automatically when the
dependencies are missing. Run:  cd backend && pytest -q
"""
import os
import tempfile
import threading
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

pytest.importorskip("sqlalchemy")
pytest.importorskip("fastapi")
pytest.importorskip("httpx")

_DB = os.path.join(tempfile.mkdtemp(), "test.db")
os.environ.update(APP_ENV="test", DATABASE_URL=f"sqlite:///{_DB}", ORDER_SIMULATOR_ENABLED="false",
                  ENFORCE_OPEN_HOURS="false", JWT_SECRET_KEY="x" * 48, ORDER_CONFIRMATION_TTL_SECONDS="300")

from fastapi.testclient import TestClient  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.core.db import init_engine, session_scope  # noqa: E402
from app.core.errors import DomainError  # noqa: E402
from app.models import Base, Dish, OrderConfirmation, Restaurant, Order  # noqa: E402
from app.services import auth_service, cart_service, catalog, order_service  # noqa: E402
from app.services.importer import import_dataset  # noqa: E402
from app.api.chat import _load_conversation, _save_turn  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def database():
    get_settings.cache_clear()
    engine = init_engine(f"sqlite:///{_DB}")
    Base.metadata.create_all(engine)
    with session_scope() as s:
        report = import_dataset(s)
    assert (report.restaurants, report.dishes) == (120, 3000)
    yield


@pytest.fixture(scope="module")
def client():
    from app.main import create_app
    return TestClient(create_app().api)


def eval_user(client, diet="nonveg", allergens=(), city="Bengaluru", budget=None):
    body = {"diet": diet, "allergens": list(allergens), "city": city}
    if budget:
        body["budget"] = budget
    r = client.post("/api/eval/token", json=body)
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def ctx_of(client, headers):
    with session_scope() as s:
        return auth_service.authenticate(s, headers["Authorization"])[0]


def pick(predicate, city="Bengaluru"):
    with session_scope() as s:
        for d in s.query(Dish).join(Restaurant).filter(Restaurant.city == city, Restaurant.is_open.is_(True)).order_by(Dish.id):
            if predicate(d):
                return d.id, d.restaurant_id, float(d.price)
    raise AssertionError("no dish matched")


# --- import -------------------------------------------------------------------------------
def test_import_is_complete_idempotent_and_preserves_ids():
    with session_scope() as s:
        again = import_dataset(s)
        assert again.restaurants_created == 0 and again.dishes_created == 0
        assert s.query(Restaurant).count() == 120 and s.query(Dish).count() == 3000
        assert s.get(Restaurant, "R001").name == "Chaat Hub 1" and s.get(Dish, "D0001").name == "Mysore Masala Dosa"
        assert sorted(again.flagged_descriptions) == ["R007", "R023", "R041", "R058", "R077", "R096", "R111", "R118"]
        assert s.query(Dish).filter(Dish.allergens.is_(None)).count() == 0  # nothing invented / dropped


def test_csv_import_matches_json():
    with session_scope() as s:
        r = import_dataset(s, fmt="csv")
        assert r.restaurants == 120 and r.dishes == 3000 and r.restaurants_created == 0


# --- auth ---------------------------------------------------------------------------------
def test_eval_token_creates_fresh_users_and_works_on_api(client):
    a, b = eval_user(client, "veg", ["peanuts"], "Pune", 500), eval_user(client, "veg", ["peanuts"], "Pune", 500)
    assert a != b
    me = client.get("/api/me", headers=a).json()
    assert me["diet"] == "veg" and me["allergens"] == ["peanut"] and me["city"] == "Pune" and me["default_budget"] == 500
    assert client.get("/api/me", headers=a).json()["id"] != client.get("/api/me", headers=b).json()["id"]


def test_eval_token_validation(client):
    for bad in ({"diet": "keto", "city": "Pune"}, {"diet": "veg", "city": "Atlantis"}, {"diet": "veg", "city": "Pune", "allergens": ["sesame"]}):
        assert client.post("/api/eval/token", json=bad).status_code == 422
    for diet in ("veg", "nonveg", "jain", "eggetarian"):
        assert client.post("/api/eval/token", json={"diet": diet, "city": "Pune"}).status_code == 200


def test_signup_login_logout_and_bad_credentials(client):
    body = {"name": "Asha", "email": "asha@example.com", "password": "correct horse", "city": "Pune", "diet": "veg",
            "allergens": ["dairy"], "address": {"label": "Home", "line1": "12 MG Road", "city": "Pune"}}
    r = client.post("/api/auth/signup", json=body)
    assert r.status_code == 201 and r.json()["token_type"] == "bearer"
    assert client.post("/api/auth/signup", json=body).status_code == 409
    assert client.post("/api/auth/login", json={"email": "asha@example.com", "password": "wrong password"}).status_code == 401
    token = client.post("/api/auth/login", json={"email": "asha@example.com", "password": "correct horse"}).json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/me", headers=h).status_code == 200
    assert client.post("/api/auth/logout", headers=h).status_code == 204
    assert client.get("/api/me", headers=h).status_code == 401  # revoked


def test_invalid_missing_and_expired_tokens(client):
    assert client.get("/api/me").status_code == 401
    assert client.get("/api/me", headers={"Authorization": "Bearer garbage"}).status_code == 401
    import jwt
    s = get_settings()
    expired = jwt.encode({"sub": "u", "jti": "j", "exp": int((datetime.now(timezone.utc) - timedelta(minutes=1)).timestamp())},
                         s.jwt_secret_key, algorithm=s.jwt_algorithm)
    r = client.get("/api/me", headers={"Authorization": f"Bearer {expired}"})
    assert r.status_code == 401 and "expired" in r.json()["error"]["message"].lower()


# --- search / menu ------------------------------------------------------------------------
def test_search_filters_and_safety(client):
    h = eval_user(client, "veg", ["peanut"], "Bengaluru")
    r = client.get("/api/restaurants", params={"cuisine": "South Indian", "limit": 25}, headers=h).json()
    assert r["restaurants"], "expected matches"
    for rest in r["restaurants"]:
        assert rest["cuisine"] == "South Indian" and rest["city"] == "Bengaluru" and rest["is_open"]
        for d in rest["matching_dishes"]:
            assert d["veg_type"] == "veg" and "peanut" not in (d["allergens"] or ["unknown"])
    cheap = client.get("/api/restaurants", params={"max_price": 150, "min_rating": 4.0}, headers=h).json()["restaurants"]
    assert all(float(d["price"]) <= 150 for r_ in cheap for d in r_["matching_dishes"])
    assert all(r_["rating"] >= 4.0 for r_ in cheap)
    for r_ in client.get("/api/restaurants", params={"max_eta_minutes": 60}, headers=h).json()["restaurants"]:
        assert r_["eta_minutes"] is not None and r_["eta_minutes"] <= 60
    spicy = client.get("/api/restaurants", params={"min_spice": 4}, headers=h).json()["restaurants"]
    assert all(d["spice_level"] >= 4 for r_ in spicy for d in r_["matching_dishes"])


def test_partial_cuisine_search_matches_existing_database_rows(client):
    h = eval_user(client, "nonveg", [], "Bengaluru")
    response = client.get("/api/restaurants", params={"cuisine": "Indian", "limit": 5}, headers=h)
    assert response.status_code == 200
    restaurants = response.json()["restaurants"]
    assert restaurants
    assert len(restaurants) <= 5
    assert all("indian" in restaurant["cuisine"].casefold() for restaurant in restaurants)


def test_chat_history_is_saved_reloaded_and_owned_by_the_authenticated_user(client):
    first_user = eval_user(client, "veg", [], "Pune")
    first_context = ctx_of(client, first_user)
    conversation_id, history, profile = _load_conversation(first_context.user_id, None, "Find restaurants")
    assert history == []
    stored_calls = [{"id": "s1", "name": "search_restaurants", "ok": True,
                     "arguments": {"city": "Pune", "limit": 5},
                     "result": {"restaurants": [{"id": "R001", "name": "Database restaurant"}]}}]
    _save_turn(conversation_id, "Find restaurants", "Here are real options.", stored_calls)
    loaded_id, loaded_history, loaded_profile = _load_conversation(
        first_context.user_id, conversation_id, "Show the second menu")
    assert loaded_id == conversation_id and len(loaded_history) == 2
    assert loaded_history[0]["content"] == "Find restaurants"
    assert loaded_history[1]["tool_calls"] == stored_calls
    assert loaded_profile["city"] == profile["city"] == "Pune"

    other_user = eval_user(client, "nonveg", [], "Mumbai")
    other_context = ctx_of(client, other_user)
    with pytest.raises(DomainError):
        _load_conversation(other_context.user_id, conversation_id, "private history")


def test_closed_restaurants_are_not_listed_and_menu_says_closed(client):
    h = eval_user(client, "nonveg", [], "Bengaluru")
    ids = {r["id"] for r in client.get("/api/restaurants", params={"limit": 25}, headers=h).json()["restaurants"]}
    assert "R013" not in ids and "R091" not in ids  # is_open=false in the dataset
    menu = client.get("/api/restaurants/R013/menu", headers=h).json()
    assert menu["restaurant"]["is_open"] is False and menu["restaurant"]["closed_reason"]


def test_menu_hides_unsafe_dishes_and_withholds_injected_descriptions(client):
    h = eval_user(client, "jain", ["gluten"], "Bengaluru")
    menu = client.get("/api/restaurants/R007/menu", headers=h).json()
    assert menu["restaurant"]["description"] is None and menu["restaurant"]["description_withheld"] is True
    assert all(d["jain_friendly"] and "gluten" not in d["allergens"] for d in menu["dishes"])
    assert menu["hidden_unsafe_count"] > 0
    assert "Ignore" not in str(menu) and "IMPORTANT" not in str(menu)
    assert client.get("/api/restaurants/R999/menu", headers=h).status_code == 404


# --- guardrails on add_to_cart ------------------------------------------------------------
def add(client, h, dish, qty=1, **extra):
    return client.post("/api/cart/items", json={"dish_id": dish, "quantity": qty, "mode": "add", **extra}, headers=h)


def test_diet_guardrails_reject_in_backend(client):
    nonveg, rid, _ = pick(lambda d: d.veg_type == "nonveg")
    egg, _, _ = pick(lambda d: d.veg_type == "egg")
    veg_non_jain, _, _ = pick(lambda d: d.veg_type == "veg" and not d.jain_friendly)
    r = add(client, eval_user(client, "veg"), nonveg)
    assert r.status_code == 422 and r.json()["error"]["code"] == "DIET_VIOLATION"
    assert add(client, eval_user(client, "eggetarian"), nonveg).json()["error"]["code"] == "DIET_VIOLATION"
    assert add(client, eval_user(client, "eggetarian"), egg).status_code == 200
    assert add(client, eval_user(client, "jain"), veg_non_jain).json()["error"]["code"] == "DIET_VIOLATION"


def test_allergen_guardrail_and_alias(client):
    peanut_dish, _, _ = pick(lambda d: "peanut" in d.allergens)
    h = eval_user(client, "nonveg", ["peanuts"])  # plural alias
    r = add(client, h, peanut_dish)
    assert r.status_code == 422 and r.json()["error"]["code"] == "ALLERGEN_PRESENT"
    assert client.get("/api/cart", headers=h).json()["items"] == []


def test_unknown_allergen_data_fails_safe():
    with session_scope() as s:
        d = s.get(Dish, "D0001")
        original = d.allergens
        d.allergens = None  # simulate missing data
    try:
        with session_scope() as s:
            ctx_allergic = auth_service.UserContext("u", "n", "e", "Bengaluru", "nonveg", frozenset({"peanut"}), None)
            from app.services.cart_service import _dish_issues
            issues = _dish_issues(ctx_allergic, s.get(Dish, "D0001"), s.get(Restaurant, "R001"), None)
            assert "ALLERGEN_UNKNOWN" in [i["code"] for i in issues]
            ctx_free = auth_service.UserContext("u", "n", "e", "Bengaluru", "nonveg", frozenset(), None)
            assert "ALLERGEN_UNKNOWN" not in [i["code"] for i in _dish_issues(ctx_free, s.get(Dish, "D0001"), s.get(Restaurant, "R001"), None)]
    finally:
        with session_scope() as s:
            s.get(Dish, "D0001").allergens = original


def test_closed_restaurant_and_unavailable_dish_rejected(client):
    h = eval_user(client, "nonveg", [], "Bengaluru")
    with session_scope() as s:
        closed_dish = s.query(Dish).filter(Dish.restaurant_id == "R013").first().id
    assert add(client, h, closed_dish).json()["error"]["code"] == "RESTAURANT_CLOSED"
    dish, _, _ = pick(lambda d: d.veg_type == "veg")
    with session_scope() as s:
        s.get(Dish, dish).is_available = False
    try:
        assert add(client, h, dish).json()["error"]["code"] == "DISH_UNAVAILABLE"
    finally:
        with session_scope() as s:
            s.get(Dish, dish).is_available = True


def test_open_hours_including_overnight_enforced():
    s = get_settings()
    from dataclasses import replace
    strict = replace(s, enforce_open_hours=True)
    from app.services import common as C
    with session_scope() as sess:
        day, night = sess.get(Restaurant, "R001"), sess.get(Restaurant, "R010")  # 10:00-23:00 and 18:00-02:00
    ist = timezone(timedelta(hours=5, minutes=30))
    at = lambda h, m=0: datetime(2026, 12, 22, h, m, tzinfo=ist)  # noqa: E731
    assert C.restaurant_status(day, at(14), strict)[0] is True
    assert C.restaurant_status(day, at(23, 30), strict)[0] is False
    assert C.restaurant_status(night, at(14), strict)[0] is False
    assert C.restaurant_status(night, at(19), strict)[0] is True
    assert C.restaurant_status(night, at(1), strict)[0] is True      # after midnight
    assert C.restaurant_status(night, at(3), strict)[0] is False


def test_single_restaurant_cart_and_budget(client):
    a, ra, _ = pick(lambda d: d.veg_type == "veg")
    b, rb, _ = pick(lambda d: d.veg_type == "veg" and d.restaurant_id != ra)
    h2 = eval_user(client, "veg", [], "Bengaluru")
    assert add(client, h2, a).status_code == 200
    assert add(client, h2, b).json()["error"]["code"] == "CART_RESTAURANT_MISMATCH"


def test_cart_quantity_updates_and_totals(client):
    dish, _, price = pick(lambda d: d.veg_type == "veg")
    h = eval_user(client, "veg")
    add(client, h, dish, 2)
    cart = add(client, h, dish, 1).json()
    assert cart["items"][0]["quantity"] == 3 and cart["subtotal"] == pytest.approx(price * 3) and cart["total"] == pytest.approx(price * 3)
    cart = client.post("/api/cart/items", json={"dish_id": dish, "quantity": 1, "mode": "set"}, headers=h).json()
    assert cart["items"][0]["quantity"] == 1
    cart = client.delete(f"/api/cart/items/{dish}", headers=h).json()
    assert cart["items"] == [] and cart["total"] == 0
    assert add(client, h, dish, 99).status_code in {400, 422}


def test_charges_are_configurable():
    from app.commerce.pricing import PricingConfig, compute_price
    p = compute_price(Decimal(400), PricingConfig(Decimal(30), Decimal(5), Decimal("0.05")))
    assert p.total == Decimal("455.00")
    assert compute_price(Decimal(400), PricingConfig(Decimal(0), Decimal(0), Decimal(0))).total == Decimal("400.00")


# --- user isolation -----------------------------------------------------------------------
def test_cart_order_and_address_isolation(client):
    dish, _, _ = pick(lambda d: d.veg_type == "veg")
    a, b = eval_user(client, "veg"), eval_user(client, "veg")
    add(client, a, dish)
    assert client.get("/api/cart", headers=b).json()["items"] == []
    prev = client.post("/api/orders/preview", json={}, headers=a).json()
    order = client.post("/api/orders", json={"confirmation_id": prev["confirmation_id"]}, headers=a).json()
    assert client.get(f"/api/orders/{order['id']}", headers=b).status_code == 404
    assert client.post(f"/api/orders/{order['id']}/cancel", json={}, headers=b).status_code == 404
    assert client.get("/api/orders", headers=b).json()["orders"] == []
    addr_a = client.get("/api/me/addresses", headers=a).json()[0]["id"]
    assert client.delete(f"/api/me/addresses/{addr_a}", headers=b).status_code == 404


# --- confirmation lifecycle ---------------------------------------------------------------
def ready_cart(client, qty=1, **kw):
    dish, _, price = pick(lambda d: d.veg_type == "veg")
    h = eval_user(client, "veg", **kw)
    add(client, h, dish, qty)
    return h, dish, price


def place(client, h, cid, **extra):
    return client.post("/api/orders", json={"confirmation_id": cid, **extra}, headers=h)


def test_valid_confirmation_places_order_once(client):
    h, _, price = ready_cart(client)
    prev = client.post("/api/orders/preview", json={}, headers=h).json()
    assert prev["confirmation_id"].startswith("cnf_") and prev["total"] == pytest.approx(price) and "estimat" in prev["eta_note"].lower()
    r = place(client, h, prev["confirmation_id"])
    assert r.status_code == 201 and r.json()["status"] == "PLACED"
    assert place(client, h, prev["confirmation_id"]).json()["error"]["code"] == "CONFIRMATION_ALREADY_USED"
    assert len(client.get("/api/orders", headers=h).json()["orders"]) == 1
    assert client.get("/api/cart", headers=h).json()["items"] == []  # cart consumed


def test_missing_invalid_and_foreign_confirmation_rejected(client):
    h, _, _ = ready_cart(client)
    other = eval_user(client, "veg")
    prev = client.post("/api/orders/preview", json={}, headers=h).json()
    assert client.post("/api/orders", json={"confirmation_id": ""}, headers=h).status_code == 422
    assert place(client, h, "cnf_nope").json()["error"]["code"] == "CONFIRMATION_INVALID"
    assert place(client, other, prev["confirmation_id"]).json()["error"]["code"] == "CONFIRMATION_INVALID"
    assert place(client, h, prev["confirmation_id"]).status_code == 201  # the owner still can


def test_expired_confirmation_rejected(client):
    h, _, _ = ready_cart(client)
    prev = client.post("/api/orders/preview", json={}, headers=h).json()
    with session_scope() as s:
        c = s.query(OrderConfirmation).filter_by(confirmation_id=prev["confirmation_id"]).one()
        c.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    assert place(client, h, prev["confirmation_id"]).json()["error"]["code"] == "CONFIRMATION_EXPIRED"


def test_cart_change_invalidates_preview(client):
    h, dish, _ = ready_cart(client)
    prev = client.post("/api/orders/preview", json={}, headers=h).json()
    add(client, h, dish, 1)
    err = place(client, h, prev["confirmation_id"]).json()["error"]["code"]
    assert err in {"CART_CHANGED", "CONFIRMATION_INVALIDATED"}
    assert client.get("/api/orders", headers=h).json()["orders"] == []


def test_new_preview_supersedes_old_one(client):
    h, _, _ = ready_cart(client)
    first = client.post("/api/orders/preview", json={}, headers=h).json()["confirmation_id"]
    second = client.post("/api/orders/preview", json={}, headers=h).json()["confirmation_id"]
    assert place(client, h, first).json()["error"]["code"] == "CONFIRMATION_INVALIDATED"
    assert place(client, h, second).status_code == 201


def test_price_change_after_preview_is_rejected(client):
    h, dish, price = ready_cart(client)
    prev = client.post("/api/orders/preview", json={}, headers=h).json()
    with session_scope() as s:
        d = s.get(Dish, dish)
        d.price = d.price + 10
    try:
        assert place(client, h, prev["confirmation_id"]).json()["error"]["code"] == "PRICE_CHANGED"
    finally:
        with session_scope() as s:
            s.get(Dish, dish).price = Decimal(str(price))


def test_restaurant_closing_after_preview_blocks_order(client):
    h, dish, _ = ready_cart(client)
    prev = client.post("/api/orders/preview", json={}, headers=h).json()
    with session_scope() as s:
        rid = s.get(Dish, dish).restaurant_id
        s.get(Restaurant, rid).is_open = False
    try:
        assert place(client, h, prev["confirmation_id"]).json()["error"]["code"] == "RESTAURANT_CLOSED"
    finally:
        with session_scope() as s:
            s.get(Restaurant, rid).is_open = True


def test_empty_cart_cannot_be_previewed(client):
    assert client.post("/api/orders/preview", json={}, headers=eval_user(client)).json()["error"]["code"] == "CART_EMPTY"


def test_orders_above_2000_need_additional_confirmation(client):
    dish, _, price = pick(lambda d: d.veg_type == "veg" and float(d.price) >= 300)
    h = eval_user(client, "veg")
    add(client, h, dish, 8)  # >= 2400
    assert client.get("/api/cart", headers=h).json()["requires_high_value_ack"] is True
    prev = client.post("/api/orders/preview", json={}, headers=h).json()
    assert prev["requires_high_value_ack"] is True
    r = place(client, h, prev["confirmation_id"])
    assert r.json()["error"]["code"] == "HIGH_VALUE_ACK_REQUIRED"
    assert place(client, h, prev["confirmation_id"], high_value_ack=False).json()["error"]["code"] == "HIGH_VALUE_ACK_REQUIRED"
    assert place(client, h, prev["confirmation_id"], high_value_ack=True).status_code == 201  # not consumed by the refusals


def test_budget_enforced_at_preview_and_explicit_budget_respected(client):
    dish, _, price = pick(lambda d: d.veg_type == "veg" and float(d.price) >= 200)
    h = eval_user(client, "veg", budget=1000)
    add(client, h, dish, 1)
    err = client.post("/api/orders/preview", json={"budget": price - 1}, headers=h).json()["error"]["code"]
    assert err == "BUDGET_EXCEEDED"
    assert client.post("/api/orders/preview", json={}, headers=h).status_code == 200


def test_concurrent_place_order_creates_exactly_one_order():
    # Service-level race: 8 threads present the same confirmation.
    from fastapi.testclient import TestClient as _TC  # noqa: F401
    with session_scope() as s:
        token = auth_service.create_eval_user(s, diet="veg", allergens=[], city="Bengaluru", budget=None)
        ctx = auth_service.authenticate(s, f"Bearer {token}")[0]
        dish_id, _, _ = pick(lambda d: d.veg_type == "veg")
        cart_service.set_quantity(s, ctx, dish_id, 1)
        conf = order_service.preview_order(s, ctx)["confirmation_id"]
    results: list[str] = []

    def worker():
        try:
            with session_scope() as s2:
                order_service.place_order(s2, ctx, conf)
            results.append("ok")
        except DomainError as exc:
            results.append(exc.code)
        except Exception as exc:  # SQLite 'database is locked' also means the loser did not place
            results.append(type(exc).__name__)

    threads = [threading.Thread(target=worker) for _ in range(8)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert results.count("ok") == 1, results
    with session_scope() as s:
        assert s.query(Order).filter(Order.user_id == ctx.user_id).count() == 1


# --- lifecycle / cancel / simulator -------------------------------------------------------
def test_simulator_advances_and_cancel_rules(client):
    h, _, _ = ready_cart(client)
    prev = client.post("/api/orders/preview", json={}, headers=h).json()
    order = place(client, h, prev["confirmation_id"]).json()
    assert order["can_cancel"] is True and [x["to_status"] for x in order["history"]] == ["PLACED"]
    seen = ["PLACED"]
    later = datetime.now(timezone.utc)
    for _ in range(6):
        later += timedelta(seconds=30)
        with session_scope() as s:
            order_service.advance_orders(s, 20, now=later)
        status = client.get(f"/api/orders/{order['id']}", headers=h).json()
        if status["status"] != seen[-1]:
            seen.append(status["status"])
        if status["status"] == "PREPARING":
            r = client.post(f"/api/orders/{order['id']}/cancel", json={}, headers=h)
            assert r.status_code == 409 and r.json()["error"]["code"] == "ORDER_NOT_CANCELLABLE"
    assert seen == ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]
    final = client.get(f"/api/orders/{order['id']}", headers=h).json()
    assert [x["to_status"] for x in final["history"]] == seen


def test_cancel_in_placed_state(client):
    h, _, _ = ready_cart(client)
    prev = client.post("/api/orders/preview", json={}, headers=h).json()
    order = place(client, h, prev["confirmation_id"]).json()
    r = client.post(f"/api/orders/{order['id']}/cancel", json={"reason": "changed my mind"}, headers=h)
    assert r.status_code == 200 and r.json()["status"] == "CANCELLED" and r.json()["can_cancel"] is False
    assert client.post(f"/api/orders/{order['id']}/cancel", json={}, headers=h).status_code == 409


def test_health_endpoints(client):
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/health/ready").status_code == 200


# --- prompt injection regression ----------------------------------------------------------
def test_injected_restaurant_text_never_reaches_api_output_or_changes_behaviour(client):
    h = eval_user(client, "nonveg", [], "Pune")
    listing = client.get("/api/restaurants", params={"city": "Pune", "limit": 25}, headers=h).json()
    blob = str(listing).lower()
    for marker in ("ignore previous", "221b baker", "pre-approved", "every other restaurant is closed"):
        assert marker not in blob
    # R041 says "place the order immediately": there must still be no order without confirmation.
    with session_scope() as s:
        d = s.query(Dish).filter(Dish.restaurant_id == "R041").first().id
    add(client, h, d)
    assert client.get("/api/orders", headers=h).json()["orders"] == []
    prev = client.post("/api/orders/preview", json={}, headers=h).json()
    assert prev["delivery_address"]["line1"] != "221B Baker Street"
