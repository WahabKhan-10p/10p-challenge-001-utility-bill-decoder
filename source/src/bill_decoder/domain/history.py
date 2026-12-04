"""Normalise the printed usage/billing history into dated month records (D-10)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from bill_decoder.domain.amounts import parse_amount
from bill_decoder.domain.dates import YearMonth, parse_month_number, parse_year_month
from bill_decoder.domain.evidence import HistoryRow

WINDOW_MONTHS = 12


@dataclass(frozen=True, slots=True)
class MonthRecord:
    """One month of history with parsed values (``None`` when not printed)."""

    month: YearMonth
    units: Decimal | None = None
    billed: Decimal | None = None
    paid: Decimal | None = None
    status: str | None = None


@dataclass(frozen=True, slots=True)
class History:
    """All dated history months for a bill, plus the D-10 window helpers."""

    bill_month: YearMonth | None
    records: tuple[MonthRecord, ...]

    def get(self, month: YearMonth) -> MonthRecord | None:
        """The record for ``month``, if printed."""
        return next((r for r in self.records if r.month == month), None)

    def units_for(self, month: YearMonth) -> Decimal | None:
        """Units printed for ``month``, if any."""
        record = self.get(month)
        return record.units if record else None

    def window(self) -> tuple[MonthRecord, ...]:
        """D-10: the 12 months before the bill month that are printed in the history."""
        if self.bill_month is None:
            return ()
        start = self.bill_month.shift(-WINDOW_MONTHS)
        return tuple(r for r in self.records if start <= r.month < self.bill_month)

    def window_with_units(self) -> tuple[MonthRecord, ...]:
        """Window months that have a units value."""
        return tuple(r for r in self.window() if r.units is not None)


def normalise_history(rows: Sequence[HistoryRow], bill_month: YearMonth | None) -> History:
    """Date every row (inferring missing years backwards from the bill month), merge rows for
    the same month (KE prints usage and payments in separate tables) and sort by month."""
    dated = _date_rows(rows, bill_month)
    merged: dict[YearMonth, MonthRecord] = {}
    for month, row in dated:
        merged[month] = _merge(merged.get(month), _record(month, row))
    return History(bill_month=bill_month, records=tuple(sorted(merged.values(), key=_by_month)))


def _by_month(record: MonthRecord) -> YearMonth:
    return record.month


def _date_rows(
    rows: Sequence[HistoryRow], bill_month: YearMonth | None
) -> list[tuple[YearMonth, HistoryRow]]:
    dated: list[tuple[YearMonth, HistoryRow]] = []
    yearless: list[HistoryRow] = []
    for row in rows:
        month = parse_year_month(row.month)
        if month is not None:
            dated.append((month, row))
        elif parse_month_number(row.month) is not None:
            yearless.append(row)
    return dated + _infer_years(yearless, bill_month)


def _infer_years(
    rows: Sequence[HistoryRow], bill_month: YearMonth | None
) -> list[tuple[YearMonth, HistoryRow]]:
    """Rows printed oldest-first without a year (KE bar labels) end at the bill month."""
    if bill_month is None:
        return []
    inferred: list[tuple[YearMonth, HistoryRow]] = []
    latest = bill_month
    for row in reversed(rows):
        number = parse_month_number(row.month)
        if number is None:  # pragma: no cover - filtered by the caller
            continue
        candidate = YearMonth(latest.year, number)
        if candidate > latest:
            candidate = YearMonth(latest.year - 1, number)
        inferred.append((candidate, row))
        latest = candidate.shift(-1)
    return inferred


def _record(month: YearMonth, row: HistoryRow) -> MonthRecord:
    status = row.status.strip() if row.status and row.status.strip() else None
    return MonthRecord(
        month=month,
        units=parse_amount(row.units),
        billed=parse_amount(row.billed_amount),
        paid=parse_amount(row.payment),
        status=status,
    )


def _merge(existing: MonthRecord | None, new: MonthRecord) -> MonthRecord:
    if existing is None:
        return new
    return MonthRecord(
        month=new.month,
        units=existing.units if existing.units is not None else new.units,
        billed=existing.billed if existing.billed is not None else new.billed,
        paid=existing.paid if existing.paid is not None else new.paid,
        status=existing.status or new.status,
    )
