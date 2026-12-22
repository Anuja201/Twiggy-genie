"""Dietary, allergen and budget guardrails. Pure functions, no I/O.

These rules are the single source of truth for every transport (REST, MCP, agent).
They are intentionally conservative: unknown or missing data is never treated as safe.

Dataset vocabulary (verified against the shipped files):
  veg_type  in {"veg", "egg", "nonveg"}
  allergens in {"dairy","gluten","soy","peanut","tree_nut","egg","shellfish"}
  explicit [] = "no allergens listed"; missing/null = "unknown"
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Iterable

DIETS: tuple[str, ...] = ("veg", "nonveg", "jain", "eggetarian")
VEG_TYPES: tuple[str, ...] = ("veg", "egg", "nonveg")
ALLERGEN_VOCAB: frozenset[str] = frozenset(
    {"dairy", "gluten", "soy", "peanut", "tree_nut", "egg", "shellfish"}
)

# 0 = strictest. A client may *narrow* the profile diet, never widen it.
DIET_STRICTNESS = {"jain": 0, "veg": 1, "eggetarian": 2, "nonveg": 3}

# Aliases a person (or LLM) may use -> canonical dataset allergens.
# Ambiguous words map to every plausible canonical value (conservative).
_ALIASES: dict[str, tuple[str, ...]] = {
    "peanuts": ("peanut",), "groundnut": ("peanut",), "groundnuts": ("peanut",),
    "ground nut": ("peanut",), "ground nuts": ("peanut",), "monkey nut": ("peanut",),
    "tree nut": ("tree_nut",), "tree nuts": ("tree_nut",), "tree_nuts": ("tree_nut",),
    "treenut": ("tree_nut",), "treenuts": ("tree_nut",), "almond": ("tree_nut",),
    "almonds": ("tree_nut",), "cashew": ("tree_nut",), "cashews": ("tree_nut",),
    "walnut": ("tree_nut",), "walnuts": ("tree_nut",), "pistachio": ("tree_nut",),
    "pistachios": ("tree_nut",), "hazelnut": ("tree_nut",), "hazelnuts": ("tree_nut",),
    "nut": ("peanut", "tree_nut"), "nuts": ("peanut", "tree_nut"),
    "milk": ("dairy",), "lactose": ("dairy",), "dairy products": ("dairy",),
    "wheat": ("gluten",), "eggs": ("egg",),
    "shrimp": ("shellfish",), "prawn": ("shellfish",), "prawns": ("shellfish",),
    "crab": ("shellfish",), "lobster": ("shellfish",), "crustacean": ("shellfish",),
    "crustaceans": ("shellfish",), "shell fish": ("shellfish",),
    "soya": ("soy",), "soybean": ("soy",), "soybeans": ("soy",), "soya bean": ("soy",),
}


class UnsupportedAllergen(ValueError):
    """The declared allergen is not tracked by the dataset, so it can never be verified."""

    def __init__(self, raw: str) -> None:
        super().__init__(raw)
        self.raw = raw


def normalize_allergen(raw: str) -> frozenset[str]:
    key = " ".join(str(raw).strip().lower().replace("-", " ").split())
    underscored = key.replace(" ", "_")
    if underscored in ALLERGEN_VOCAB:
        return frozenset({underscored})
    if key in _ALIASES:
        return frozenset(_ALIASES[key])
    raise UnsupportedAllergen(str(raw))


def normalize_allergens(raws: Iterable[str] | None) -> frozenset[str]:
    out: set[str] = set()
    for raw in raws or ():
        out |= normalize_allergen(raw)
    return frozenset(out)


def stricter_diet(a: str, b: str | None) -> str:
    """Return the stricter of two diets (a client can only narrow, never widen)."""
    if b is None or b not in DIET_STRICTNESS:
        return a
    return a if DIET_STRICTNESS[a] <= DIET_STRICTNESS[b] else b


@dataclass(frozen=True)
class Violation:
    code: str
    message: str


@dataclass(frozen=True)
class DishFacts:
    id: str
    name: str
    veg_type: str | None
    jain_friendly: bool | None
    allergens: tuple[str, ...] | None  # None = unknown

    @classmethod
    def of(cls, dish: Any) -> "DishFacts":
        allergens = getattr(dish, "allergens", None)
        return cls(
            id=dish.id,
            name=dish.name,
            veg_type=getattr(dish, "veg_type", None),
            jain_friendly=getattr(dish, "jain_friendly", None),
            allergens=None if allergens is None else tuple(str(a) for a in allergens),
        )


@dataclass(frozen=True)
class SafetyVerdict:
    ok: bool
    violations: tuple[Violation, ...] = field(default_factory=tuple)

    @property
    def codes(self) -> list[str]:
        return [v.code for v in self.violations]

    @property
    def message(self) -> str:
        return "; ".join(v.message for v in self.violations)


def check_dish(dish: DishFacts, diet: str, user_allergens: frozenset[str]) -> SafetyVerdict:
    """Decide whether ``dish`` is acceptable for a user with ``diet`` and ``user_allergens``."""
    bad: list[Violation] = []
    vt = dish.veg_type
    if diet not in DIET_STRICTNESS:
        bad.append(Violation("DIET_UNKNOWN", f"Unknown dietary preference {diet!r}."))
    elif vt not in VEG_TYPES:
        bad.append(Violation("DIET_UNVERIFIABLE", f"{dish.name}: dietary classification is missing, so it cannot be confirmed as suitable."))
    elif diet == "veg" and vt != "veg":
        bad.append(Violation("DIET_VIOLATION", f"{dish.name} is not vegetarian ({vt})."))
    elif diet == "eggetarian" and vt == "nonveg":
        bad.append(Violation("DIET_VIOLATION", f"{dish.name} is non-vegetarian; eggetarian diets allow vegetarian and egg dishes only."))
    elif diet == "jain":
        if dish.jain_friendly is None:
            bad.append(Violation("DIET_UNVERIFIABLE", f"{dish.name}: Jain-friendliness is not recorded, so it cannot be confirmed."))
        elif not dish.jain_friendly or vt != "veg":
            bad.append(Violation("DIET_VIOLATION", f"{dish.name} is not marked Jain-friendly."))

    if user_allergens:
        if dish.allergens is None:
            bad.append(Violation("ALLERGEN_UNKNOWN", f"{dish.name}: allergen information is unknown, so it cannot be confirmed safe for your allergies."))
        else:
            present = user_allergens & normalize_allergens_lenient(dish.allergens)
            if present:
                bad.append(Violation("ALLERGEN_PRESENT", f"{dish.name} contains {', '.join(sorted(present))}, which you are allergic to."))
    return SafetyVerdict(ok=not bad, violations=tuple(bad))


def normalize_allergens_lenient(raws: Iterable[str]) -> frozenset[str]:
    """Normalise dish-side allergens; an unrecognised dish allergen is kept verbatim so
    it can still match (never silently dropped)."""
    out: set[str] = set()
    for raw in raws:
        try:
            out |= normalize_allergen(raw)
        except UnsupportedAllergen:
            out.add(str(raw).strip().lower())
    return frozenset(out)


# --- Budget -----------------------------------------------------------------------------

def effective_budget(default_budget: Decimal | None, explicit: Decimal | None) -> Decimal | None:
    """An explicit per-request budget stated by the user overrides the profile default.

    The budget is never raised implicitly: callers must pass ``explicit`` only when the
    customer actually stated one, and the order preview always shows the budget in force.
    """
    return explicit if explicit is not None else default_budget


def exceeds_high_value(total: Decimal, threshold: Decimal) -> bool:
    return total > threshold
