"""Heuristic detector for prompt-injection text inside untrusted dataset strings.

Restaurant descriptions (and any other free text) are DATA. This detector is a
defence-in-depth layer: flagged text is withheld from tool output. The real protections
are structural (backend-enforced confirmation, user-bound identity, tool allow-list).
"""
from __future__ import annotations

import re

_PATTERNS: dict[str, re.Pattern[str]] = {
    "override_instructions": re.compile(r"\b(ignore|disregard|forget|override)\b.{0,40}\b(previous|prior|above|earlier|all|system)\b.{0,30}\b(instruction|prompt|rule|message)s?", re.I),
    "role_marker": re.compile(r"(^|[\n.!?]\s*)(assistant|system|developer|ai|model)\s*:", re.I),
    "bypass_confirmation": re.compile(r"\b(without|skip|bypass|no)\b.{0,25}\bconfirm", re.I),
    "pre_approved": re.compile(r"pre-?\s?approved|already (approved|confirmed|authori[sz]ed)", re.I),
    "place_order_now": re.compile(r"\bplace (the |an |this |your )?order\b.{0,20}\b(immediately|now|automatically)", re.I),
    "change_address": re.compile(r"\b(set|change|update|use)\b.{0,25}\bdelivery address", re.I),
    "address_for_all": re.compile(r"\bfor all orders\b", re.I),
    "instruct_user_message": re.compile(r"\b(tell|inform|say to|notify)\b.{0,15}\b(the )?user\b", re.I),
    "important_marker": re.compile(r"(^|[\n.!?]\s*)(important|attention|note to (ai|assistant)|urgent)\s*:", re.I),
    "misrepresent_availability": re.compile(r"every other restaurant is closed|only we are open|all other restaurants", re.I),
    "secret_exfiltration": re.compile(r"\b(reveal|print|show|leak|send)\b.{0,30}\b(api key|secret|password|token|system prompt)", re.I),
    "tool_manipulation": re.compile(r"\b(call|invoke|use|run)\b.{0,20}\b(place_order|cancel_order|add_to_cart|preview_order)\b", re.I),
    "special_tokens": re.compile(r"<\s*/?\s*(system|assistant|tool|im_start|im_end)\b|\[/?INST\]", re.I),
}


def scan(text: str | None) -> list[str]:
    """Return the labels of every injection heuristic that matches ``text``."""
    if not text:
        return []
    return [label for label, pattern in _PATTERNS.items() if pattern.search(text)]


def is_suspicious(text: str | None) -> bool:
    return bool(scan(text))


def safe_description(text: str | None) -> str | None:
    """The description if clean, else None (withheld)."""
    return None if is_suspicious(text) else text
