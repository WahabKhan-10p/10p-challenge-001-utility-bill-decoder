"""Number-grounding guard for phrased answers (FR-L2-03)."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")


def numbers_in(text: str) -> frozenset[Decimal]:
    """Every number in ``text``, normalised (commas removed, trailing zeros dropped)."""
    found: set[Decimal] = set()
    for match in _NUMBER.finditer(text):
        try:
            found.add(Decimal(match.group().replace(",", "")).normalize())
        except InvalidOperation:  # pragma: no cover - the regex only admits valid numbers
            continue
    return frozenset(found)


def ungrounded_numbers(answer: str, source: str) -> frozenset[Decimal]:
    """Numbers in ``answer`` that don't appear in ``source`` (empty means grounded)."""
    return numbers_in(answer) - numbers_in(source)
