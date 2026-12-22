"""Domain errors shared by the REST API, the MCP tools and the agent.

Every business-rule rejection is a ``DomainError`` with a stable machine-readable
``code``; transport layers decide how to render it (HTTP status or MCP error envelope).
"""
from __future__ import annotations

from typing import Any


class DomainError(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        status: int = 400,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        self.details = details or {}

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"code": self.code, "message": self.message}
        if self.details:
            out["details"] = self.details
        return out


# --- Convenience constructors (keep codes in one place) -----------------------------

def unauthorized(message: str = "Authentication required") -> DomainError:
    return DomainError("UNAUTHORIZED", message, 401)


def not_found(what: str, code: str | None = None) -> DomainError:
    return DomainError(code or f"{what.upper().replace(' ', '_')}_NOT_FOUND", f"{what} not found", 404)


def validation_error(message: str, details: dict[str, Any] | None = None) -> DomainError:
    return DomainError("VALIDATION_ERROR", message, 422, details)


def conflict(code: str, message: str, details: dict[str, Any] | None = None) -> DomainError:
    return DomainError(code, message, 409, details)
