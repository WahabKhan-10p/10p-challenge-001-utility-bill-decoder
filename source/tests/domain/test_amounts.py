from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from bill_decoder.domain.amounts import parse_amount, to_json_number


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Rs. 19,964", Decimal("19964")),
        ("38209CR", Decimal("-38209")),
        ("54770 CR", Decimal("-54770")),
        ("-0.53", Decimal("-0.53")),
        ("Rs. -0.53", Decimal("-0.53")),
        ("3,430.24", Decimal("3430.24")),
        ("-2,577.00", Decimal("-2577.00")),
        ("PKR 1,234", Decimal("1234")),
        ("39411 / 2", Decimal("39411")),
        ("(1,442.74)", Decimal("-1442.74")),
        ("3 kW", Decimal("3")),
        ("Rs.3,716/-", Decimal("3716")),
        ("0", Decimal("0")),
        ("\u22120.53", Decimal("-0.53")),
        ("\u20130.53", Decimal("-0.53")),
        ("\u20140.53", Decimal("-0.53")),
        ("0.53-", Decimal("-0.53")),
        ("CR 5", Decimal("-5")),
        ("Rs. CR 1,200", Decimal("-1200")),
    ],
)
def test_parse_amount_handles_printed_formats(raw: str, expected: Decimal) -> None:
    assert parse_amount(raw) == expected


@pytest.mark.parametrize("raw", [None, "", "   ", "-", "N/A", "Rs."])
def test_parse_amount_returns_none_when_no_number_is_printed(raw: str | None) -> None:
    assert parse_amount(raw) is None


@given(st.decimals(min_value=-(10**9), max_value=10**9, places=2, allow_nan=False))
def test_parse_amount_round_trips_comma_formatted_values(value: Decimal) -> None:
    printed = f"{abs(value):,.2f}"
    raw = f"{printed}CR" if value < 0 else printed
    assert parse_amount(raw) == value


def test_to_json_number_keeps_integers_as_int() -> None:
    assert to_json_number(Decimal("900.00")) == 900
    assert isinstance(to_json_number(Decimal("900.00")), int)


def test_to_json_number_keeps_printed_decimals() -> None:
    assert to_json_number(Decimal("3430.24")) == 3430.24
    assert to_json_number(Decimal("-0.53")) == -0.53


def test_to_json_number_passes_none_through() -> None:
    assert to_json_number(None) is None
