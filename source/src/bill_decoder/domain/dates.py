"""Parsing of printed bill dates and months (FR-L1-04)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

_MONTHS = {
    name: number
    for number, name in enumerate(
        ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"],
        start=1,
    )
}
_MONTH_NAMES = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)
_ORDINAL = re.compile(r"(\d+)(ST|ND|RD|TH)\b")
_LETTER_DIGIT = re.compile(r"(?<=[A-Z])(?=\d)|(?<=\d)(?=[A-Z])")
_SEPARATORS = re.compile(r"[\s\-/.,]+")
_FOUR_DIGIT_YEAR = 4
_DAY_MONTH_YEAR = 3
_MONTH_YEAR = 2
_TWO_DIGIT_YEAR = 2
_MONTHS_PER_YEAR = 12
_MONTH_ABBREVIATION = 3


@dataclass(frozen=True, slots=True, order=True)
class YearMonth:
    """A calendar month, e.g. the bill month or a history row."""

    year: int
    month: int

    @property
    def index(self) -> int:
        """Months since year 0, for arithmetic."""
        return self.year * 12 + self.month - 1

    @property
    def iso(self) -> str:
        """``YYYY-MM``."""
        return f"{self.year:04d}-{self.month:02d}"

    @property
    def label(self) -> str:
        """Spelled-out label, e.g. ``July 2025``."""
        return f"{_MONTH_NAMES[self.month - 1]} {self.year}"

    @property
    def month_name(self) -> str:
        """Month name without the year, e.g. ``July``."""
        return _MONTH_NAMES[self.month - 1]

    def shift(self, months: int) -> YearMonth:
        """Return the month ``months`` later (negative for earlier)."""
        index = self.index + months
        return YearMonth(index // 12, index % 12 + 1)


def _tokens(raw: str) -> list[str]:
    text = _ORDINAL.sub(r"\1", raw.upper())
    text = _LETTER_DIGIT.sub(" ", text)
    return [token for token in _SEPARATORS.split(text) if token]


def _year(token: str) -> int | None:
    if not token.isdigit() or len(token) not in (_TWO_DIGIT_YEAR, _FOUR_DIGIT_YEAR):
        return None
    value = int(token)
    return 2000 + value if len(token) == _TWO_DIGIT_YEAR else value  # 2-digit years: 20YY


def _month(token: str) -> int | None:
    if token.isdigit():
        number = int(token)
        return number if 1 <= number <= _MONTHS_PER_YEAR else None
    if len(token) < _MONTH_ABBREVIATION or not token.isalpha():
        return None
    return _MONTHS.get(token[:_MONTH_ABBREVIATION])


def _safe_date(year: int | None, month: int | None, day: str) -> date | None:
    if year is None or month is None or not day.isdigit():
        return None
    try:
        return date(year, month, int(day))
    except ValueError:
        return None


def parse_date(raw: str | None) -> date | None:
    """Parse ``07-Apr-2026``, ``03-Apr-26``, ``21st Apr 2026``, ``17 JUL 26``, ``2026-04-21``.

    Returns ``None`` for anything that is not a complete, valid calendar date.
    """
    if not raw:
        return None
    tokens = _tokens(raw)
    if len(tokens) != _DAY_MONTH_YEAR:
        return None
    first, middle, last = tokens
    if len(first) == _FOUR_DIGIT_YEAR and first.isdigit():  # ISO: YYYY-MM-DD
        return _safe_date(_year(first), _month(middle), last)
    return _safe_date(_year(last), _month(middle), first)  # day-first, as printed in Pakistan


def parse_month_number(raw: str | None) -> int | None:
    """Month number from a bare month name such as ``Apr`` (no year), else ``None``."""
    if not raw:
        return None
    tokens = _tokens(raw)
    if len(tokens) != 1 or tokens[0].isdigit():
        return None
    return _month(tokens[0])


def parse_year_month(raw: str | None) -> YearMonth | None:
    """Parse a bill or history month: ``Apr-26``, ``JUL 2026``, ``Sep25``, ``03/26``, ``2026-04``.

    Returns ``None`` unless both a month and a year are printed.
    """
    if not raw:
        return None
    tokens = _tokens(raw)
    if len(tokens) != _MONTH_YEAR:
        return None
    first, second = tokens
    if len(first) == _FOUR_DIGIT_YEAR and first.isdigit():
        year, month = _year(first), _month(second)
    else:
        year, month = _year(second), _month(first)
    if year is None or month is None:
        return None
    return YearMonth(year, month)
