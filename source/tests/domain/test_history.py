from decimal import Decimal

from bill_decoder.domain.dates import YearMonth, parse_month_number
from bill_decoder.domain.evidence import HistoryRow
from bill_decoder.domain.history import normalise_history


def _row(
    month: str,
    units: str | None = None,
    billed: str | None = None,
    paid: str | None = None,
    status: str | None = None,
) -> HistoryRow:
    return HistoryRow(month=month, units=units, billed_amount=billed, payment=paid, status=status)


def test_bar_labels_without_years_are_dated_backwards_from_the_bill_month() -> None:
    months = [
        *("Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"),
        *("Jan", "Feb", "Mar", "Apr"),
    ]
    history = normalise_history([_row(m, str(i)) for i, m in enumerate(months)], YearMonth(2026, 4))
    assert history.records[0].month == YearMonth(2025, 4)
    assert history.records[-1].month == YearMonth(2026, 4)
    assert history.units_for(YearMonth(2025, 12)) == Decimal(8)
    assert len(history.window()) == 12


def test_yearless_rows_are_dropped_without_a_bill_month() -> None:
    assert normalise_history([_row("Apr", "1")], None).records == ()
    assert normalise_history([_row("Apr-26", "1")], None).window() == ()


def test_unparseable_months_are_ignored() -> None:
    assert normalise_history([_row("Total", "5")], YearMonth(2026, 4)).records == ()


def test_rows_for_the_same_month_are_merged() -> None:
    rows = [_row("Mar-26", "115"), _row("03/26", None, "2,577.31", "2577.00", " ")]
    record = normalise_history(rows, YearMonth(2026, 4)).records[0]
    assert (record.units, record.billed, record.paid) == (
        Decimal(115),
        Decimal("2577.31"),
        Decimal("2577.00"),
    )
    assert record.status is None


def test_status_is_kept_when_printed() -> None:
    history = normalise_history([_row("Jan26", "105", status="EX")], YearMonth(2026, 9))
    assert history.records[0].status == "EX"
    assert history.get(YearMonth(2020, 1)) is None


def test_parse_month_number_reads_bare_month_names_only() -> None:
    assert parse_month_number("Apr") == 4
    assert parse_month_number("September") == 9
    assert parse_month_number(None) is None
    assert parse_month_number("04") is None
    assert parse_month_number("Apr-26") is None
