"""Idempotent dataset importer (JSON preferred, CSV supported).

Parsing is pure (``load_*``) so it is testable without a database; ``import_dataset`` upserts
on the dataset ids, so repeated runs never duplicate rows. Nothing is invented: a missing
allergen field becomes NULL (= unknown), never ``[]``.
"""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.commerce import injection
from app.core.logging import get_logger
from app.models import Dish, Restaurant

log = get_logger("importer")
DEFAULT_DATASET_DIR = Path(__file__).resolve().parents[3] / "dataset"


def _bool(value: Any) -> bool | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in {"true", "1", "yes"}:
        return True
    if text in {"false", "0", "no"}:
        return False
    raise ValueError(f"not a boolean: {value!r}")


def _num(value: Any, cast):
    return None if value is None or value == "" else cast(value)


def _allergens_json(value: Any) -> list[str] | None:
    """JSON list -> list ([] stays []); missing/None -> None (unknown)."""
    if value is None:
        return None
    if isinstance(value, list):
        return [str(a).strip().lower() for a in value if str(a).strip()]
    raise ValueError(f"allergens must be a list, got {value!r}")


def _allergens_csv(raw: str | None) -> list[str] | None:
    """CSV: '' -> [] (explicit empty cell), column absent -> None (handled by caller)."""
    if raw is None:
        return None
    return [a.strip().lower() for a in raw.split(";") if a.strip()]


def load_restaurants(path: Path) -> list[dict[str, Any]]:
    if path.suffix == ".json":
        rows = json.loads(path.read_text(encoding="utf-8"))
    else:
        with path.open(newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
    out = []
    for r in rows:
        out.append(dict(
            id=r["id"], name=r["name"], city=r["city"], cuisine=r["cuisine"],
            description=r.get("description"), lat=_num(r.get("lat"), float), lng=_num(r.get("lng"), float),
            rating=_num(r.get("rating"), float), open_hours=r.get("open_hours") or None,
            is_open=bool(_bool(r.get("is_open"))), price_band=_num(r.get("price_band"), int)))
    return out


def load_dishes(path: Path) -> list[dict[str, Any]]:
    out = []
    if path.suffix == ".json":
        for d in json.loads(path.read_text(encoding="utf-8")):
            out.append(dict(
                id=d["id"], restaurant_id=d["restaurant_id"], name=d["name"], veg_type=d.get("veg_type"),
                jain_friendly=_bool(d.get("jain_friendly")), spice_level=_num(d.get("spice_level"), int),
                allergens=_allergens_json(d.get("allergens")), price=_num(d.get("price"), float),
                prep_minutes=_num(d.get("prep_minutes"), int), rating=_num(d.get("rating"), float)))
    else:
        with path.open(newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            has_allergen_col = "allergens" in (reader.fieldnames or [])
            for d in reader:
                out.append(dict(
                    id=d["id"], restaurant_id=d["restaurant_id"], name=d["name"], veg_type=d.get("veg_type") or None,
                    jain_friendly=_bool(d.get("jain_friendly")), spice_level=_num(d.get("spice_level"), int),
                    allergens=_allergens_csv(d.get("allergens")) if has_allergen_col else None,
                    price=_num(d.get("price"), float), prep_minutes=_num(d.get("prep_minutes"), int),
                    rating=_num(d.get("rating"), float)))
    return out


@dataclass
class ImportReport:
    restaurants: int
    dishes: int
    flagged_descriptions: list[str]
    restaurants_created: int
    restaurants_updated: int
    dishes_created: int
    dishes_updated: int

    def as_dict(self) -> dict[str, Any]:
        return self.__dict__.copy()


def validate(restaurants: list[dict], dishes: list[dict]) -> None:
    rids = {r["id"] for r in restaurants}
    if len(rids) != len(restaurants):
        raise ValueError("duplicate restaurant ids in dataset")
    if len({d["id"] for d in dishes}) != len(dishes):
        raise ValueError("duplicate dish ids in dataset")
    orphans = [d["id"] for d in dishes if d["restaurant_id"] not in rids]
    if orphans:
        raise ValueError(f"dishes reference unknown restaurants: {orphans[:5]}")
    missing_price = [d["id"] for d in dishes if d["price"] is None]
    if missing_price:
        raise ValueError(f"dishes without price (not importable): {missing_price[:5]}")


def import_dataset(session: Session, dataset_dir: Path | str | None = None, fmt: str = "json") -> ImportReport:
    base = Path(dataset_dir) if dataset_dir else DEFAULT_DATASET_DIR
    ext = "json" if fmt == "json" else "csv"
    restaurants = load_restaurants(base / "restaurants" / f"restaurants.{ext}")
    dishes = load_dishes(base / "dishes" / f"dishes.{ext}")
    validate(restaurants, dishes)

    flagged: list[str] = []
    r_new = r_upd = d_new = d_upd = 0
    existing_r = {r.id: r for r in session.query(Restaurant).all()}
    for row in restaurants:
        row = dict(row)
        row["description_flagged"] = injection.is_suspicious(row["description"])
        if row["description_flagged"]:
            flagged.append(row["id"])
        obj = existing_r.get(row["id"])
        if obj is None:
            session.add(Restaurant(**row))
            r_new += 1
        else:
            for k, v in row.items():
                setattr(obj, k, v)
            r_upd += 1
    session.flush()

    existing_d = {d.id: d for d in session.query(Dish).all()}
    for row in dishes:
        obj = existing_d.get(row["id"])
        if obj is None:
            session.add(Dish(**row, is_available=True))
            d_new += 1
        else:  # keep the operational is_available flag untouched
            for k, v in row.items():
                setattr(obj, k, v)
            d_upd += 1
    session.flush()
    report = ImportReport(len(restaurants), len(dishes), flagged, r_new, r_upd, d_new, d_upd)
    log.info("dataset imported", extra=report.as_dict())
    return report
