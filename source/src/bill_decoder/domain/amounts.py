"""Parsing of printed bill amounts into exact decimals (FR-L1-03)."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
_CREDIT_SUFFIX = re.compile(r"\d\s*CR\b", re.IGNORECASE)


def parse_amount(raw: str | None) -> Decimal | None:
    """Turn a printed amount ("Rs. 19,964", "38209CR", "-0.53") into a Decimal.

    The first number in the text is used ("39411 / 2" -> 39411). A ``CR`` suffix,
    a leading minus or surrounding parentheses make the value negative.
    Returns ``None`` when no number is printed.
    """
    if raw is None:
        return None
    match = _NUMBER.search(raw)
    if match is None:
        return None
    try:
        value = Decimal(match.group().replace(",", ""))
    except InvalidOperation:  # pragma: no cover - the regex only admits valid numbers
        return None
    if _is_negative(raw, match.start()):
        value = -value
    return value


def _is_negative(raw: str, number_start: int) -> bool:
    prefix = raw[:number_start].rstrip()
    if prefix.endswith("-") or prefix.endswith("("):
        return True
    return _CREDIT_SUFFIX.search(raw) is not None


def to_json_number(value: Decimal | None) -> int | float | None:
    """Render a Decimal as a JSON number: integral values become int, others keep decimals."""
    if value is None:
        return None
    if value == value.to_integral_value():
        return int(value)
    return float(value)
