"""Number formatting for answers, matching the guide's sample answers (§6.2)."""

from __future__ import annotations

from collections.abc import Sequence
from decimal import ROUND_HALF_UP, Decimal

_CENT = Decimal("0.01")
_TENTH = Decimal("0.1")


def round2(value: Decimal) -> Decimal:
    """Round money to paisa (half-up, as printed bills do)."""
    return value.quantize(_CENT, rounding=ROUND_HALF_UP)


def round1(value: Decimal) -> Decimal:
    """Round to one decimal place (averages, percentages)."""
    return value.quantize(_TENTH, rounding=ROUND_HALF_UP)


def pkr(value: Decimal) -> str:
    """``PKR 1,234.56``; negative values keep a leading minus (credits)."""
    sign = "-" if value < 0 else ""
    return f"{sign}PKR {abs(round2(value)):,.2f}"


def units(value: Decimal) -> str:
    """Units with thousands separators; decimals only when present."""
    if value == value.to_integral_value():
        return f"{int(value):,}"
    return f"{round1(value):,}"


def one_dp(value: Decimal) -> str:
    """A value rounded to one decimal place, e.g. averages."""
    return f"{round1(value):,}"


def percent(value: Decimal) -> str:
    """``16.6%``."""
    return f"{round1(value)}%"


def join_words(items: Sequence[str]) -> str:
    """``a``, ``a and b``, ``a, b and c``."""
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    return f"{', '.join(items[:-1])} and {items[-1]}"
