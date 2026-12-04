from datetime import date

import pytest
from hypothesis import given
from hypothesis import strategies as st

from bill_decoder.domain.dates import YearMonth, parse_date, parse_year_month


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("07-Apr-2026", date(2026, 4, 7)),
        ("03-Apr-26", date(2026, 4, 3)),
        ("21st Apr 2026", date(2026, 4, 21)),
        ("22nd Sep 2026", date(2026, 9, 22)),
        ("17 JUL 26", date(2026, 7, 17)),
        ("08 OCT 26", date(2026, 10, 8)),
        ("12-OCT-26", date(2026, 10, 12)),
        ("2026-04-21", date(2026, 4, 21)),
        ("21/04/2026", date(2026, 4, 21)),
        ("21 April 2026", date(2026, 4, 21)),
    ],
)
def test_parse_date_handles_printed_formats(raw: str, expected: date) -> None:
    assert parse_date(raw) == expected


@pytest.mark.parametrize("raw", [None, "", "Till 01--CT", "31-Feb-2026", "Apr-26", "hello"])
def test_parse_date_returns_none_for_unreadable_or_invalid(raw: str | None) -> None:
    assert parse_date(raw) is None


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Apr-26", YearMonth(2026, 4)),
        ("JUL 2026", YearMonth(2026, 7)),
        ("SEP 26", YearMonth(2026, 9)),
        ("MAR 2026", YearMonth(2026, 3)),
        ("Sep25", YearMonth(2025, 9)),
        ("03/26", YearMonth(2026, 3)),
        ("2026-04", YearMonth(2026, 4)),
        ("September 2025", YearMonth(2025, 9)),
    ],
)
def test_parse_year_month_handles_printed_formats(raw: str, expected: YearMonth) -> None:
    assert parse_year_month(raw) == expected


@pytest.mark.parametrize("raw", [None, "", "Apr", "13/26", "Total"])
def test_parse_year_month_returns_none_without_a_full_month(raw: str | None) -> None:
    assert parse_year_month(raw) is None


def test_year_month_formats_and_shifts() -> None:
    ym = YearMonth(2026, 1)
    assert ym.iso == "2026-01"
    assert ym.label == "January 2026"
    assert ym.shift(-1) == YearMonth(2025, 12)
    assert ym.shift(13) == YearMonth(2027, 2)


@given(st.integers(2000, 2090), st.integers(1, 12), st.integers(-60, 60))
def test_year_month_shift_is_reversible(year: int, month: int, delta: int) -> None:
    ym = YearMonth(year, month)
    assert ym.shift(delta).shift(-delta) == ym
    assert ym.shift(delta).index - ym.index == delta
