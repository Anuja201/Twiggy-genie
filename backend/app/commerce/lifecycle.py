"""Order lifecycle state machine.

PLACED -> ACCEPTED -> PREPARING -> OUT_FOR_DELIVERY -> DELIVERED
Cancellation is allowed only while the restaurant has not started cooking
(PLACED, ACCEPTED). CANCELLED and DELIVERED are terminal.
"""
from __future__ import annotations

PLACED, ACCEPTED, PREPARING = "PLACED", "ACCEPTED", "PREPARING"
OUT_FOR_DELIVERY, DELIVERED, CANCELLED = "OUT_FOR_DELIVERY", "DELIVERED", "CANCELLED"

FLOW: tuple[str, ...] = (PLACED, ACCEPTED, PREPARING, OUT_FOR_DELIVERY, DELIVERED)
ALL_STATUSES: tuple[str, ...] = FLOW + (CANCELLED,)
TERMINAL: frozenset[str] = frozenset({DELIVERED, CANCELLED})
CANCELLABLE: frozenset[str] = frozenset({PLACED, ACCEPTED})

TRANSITIONS: dict[str, frozenset[str]] = {
    PLACED: frozenset({ACCEPTED, CANCELLED}),
    ACCEPTED: frozenset({PREPARING, CANCELLED}),
    PREPARING: frozenset({OUT_FOR_DELIVERY}),
    OUT_FOR_DELIVERY: frozenset({DELIVERED}),
    DELIVERED: frozenset(),
    CANCELLED: frozenset(),
}


class InvalidTransition(ValueError):
    pass


def can_transition(current: str, new: str) -> bool:
    return new in TRANSITIONS.get(current, frozenset())


def assert_transition(current: str, new: str) -> None:
    if not can_transition(current, new):
        raise InvalidTransition(f"Cannot move order from {current} to {new}")


def next_status(current: str) -> str | None:
    """The next forward step in the happy path, or None when terminal."""
    if current not in FLOW or current == DELIVERED:
        return None
    return FLOW[FLOW.index(current) + 1]


def is_cancellable(status: str) -> bool:
    return status in CANCELLABLE
