"""Parsing of printed bill amounts into exact decimals (FR-L1-03)."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
_CREDIT_SUFFIX = re.compile(r"\d\s*CR\b", re.IGNORECASE)
_CREDIT_PREFIX = re.compile(r"\bCR\s*$", re.IGNORECASE)
_MINUS_SIGNS = "-\u2212\u2013\u2014"  # hyphen, Unicode minus, en dash, em dash


def parse_amount(raw: str | None) -> Decimal | None:
    """Turn a printed amount ("Rs. 19,964", "38209CR", "-0.53") into a Decimal.

    The first number in the text is used ("39411 / 2" -> 39411). A ``CR`` suffix,
    a leading or trailing minus (also U+2212, en/em dash), a ``CR`` prefix or
    surrounding parentheses make the value negative.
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
    if _is_negative(raw, match.start(), match.end()):
        value = -value
    return value


def _is_negative(raw: str, number_start: int, number_end: int) -> bool:
    prefix = raw[:number_start].rstrip()
    if prefix.endswith(tuple(_MINUS_SIGNS)) or prefix.endswith("("):
        return True
    if raw[number_end:].startswith(tuple(_MINUS_SIGNS)):  # "0.53-"; "3,716/-" is not a sign
        return True
    return _CREDIT_PREFIX.search(prefix) is not None or _CREDIT_SUFFIX.search(raw) is not None


def to_json_number(value: Decimal | None) -> int | float | None:
    """Render a Decimal as a JSON number: integral values become int, others keep decimals."""
    if value is None:
        return None
    if value == value.to_integral_value():
        return int(value)
    return float(value)
