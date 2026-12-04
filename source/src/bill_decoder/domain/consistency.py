"""Consistency checks on a projected bill (FR-L1-17). They flag; they never change values."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from decimal import Decimal

from bill_decoder.domain.level1 import Level1Bill

TOLERANCE_PKR = Decimal("1.00")


@dataclass(frozen=True, slots=True)
class CheckFailure:
    """A failed check and the fields it disputes (candidates for a targeted re-read)."""

    check: str
    fields: tuple[str, ...]
    detail: str


def _close(left: Decimal, right: Decimal) -> bool:
    return abs(left - right) <= TOLERANCE_PKR


def _readings(bill: Level1Bill) -> CheckFailure | None:
    prev, cur, units = bill.previous_reading, bill.current_reading, bill.units_consumed
    if prev is None or cur is None or units is None or cur - prev == units:
        return None
    return CheckFailure(
        "readings_vs_units",
        ("previous_reading", "current_reading", "units_consumed"),
        f"{cur} - {prev} != {units} (meter factor or multi-meter?)",
    )


def _sum_matches(
    name: str, amounts: Sequence[Decimal], total: Decimal | None, fields: tuple[str, ...]
) -> CheckFailure | None:
    if not amounts or total is None or _close(sum(amounts, Decimal(0)), total):
        return None
    return CheckFailure(name, fields, f"lines sum to {sum(amounts, Decimal(0))}, total {total}")


def _charges_sum(bill: Level1Bill) -> CheckFailure | None:
    return _sum_matches(
        "charges_vs_total",
        [c.amount for c in bill.charges],
        bill.total_charges,
        ("charges", "total_charges"),
    )


def _taxes_sum(bill: Level1Bill) -> CheckFailure | None:
    return _sum_matches(
        "taxes_vs_total", [t.amount for t in bill.taxes], bill.total_taxes, ("taxes", "total_taxes")
    )


def _current_bill(bill: Level1Bill) -> CheckFailure | None:
    parts = (bill.total_charges, bill.total_taxes, bill.current_bill)
    if None in parts or not bill.taxes:
        return None  # only meaningful for itemised layouts
    charges, taxes, current = (p for p in parts if p is not None)
    if _close(charges + taxes, current):
        return None
    return CheckFailure(
        "charges_plus_taxes_vs_current_bill",
        ("total_charges", "total_taxes", "current_bill"),
        f"{charges} + {taxes} != {current}",
    )


def _payable_order(bill: Level1Bill) -> CheckFailure | None:
    within, after = bill.payable_within_due_date, bill.payable_after_due_date
    if within is None or after is None or within <= 0 or after >= within:
        return None
    return CheckFailure(
        "payable_after_ge_within",
        ("payable_within_due_date", "payable_after_due_date"),
        f"after {after} < within {within}",
    )


def _date_order(bill: Level1Bill) -> CheckFailure | None:
    reading, issue, due = bill.reading_date, bill.issue_date, bill.due_date
    if reading and issue and reading > issue:
        return CheckFailure("date_order", ("reading_date", "issue_date"), f"{reading} > {issue}")
    if issue and due and due <= issue:
        return CheckFailure("date_order", ("issue_date", "due_date"), f"{due} <= {issue}")
    return None


_CHECKS: tuple[Callable[[Level1Bill], CheckFailure | None], ...] = (
    _readings,
    _taxes_sum,
    _current_bill,
    _payable_order,
    _date_order,
)


def check_consistency(bill: Level1Bill, *, itemised: bool = True) -> tuple[CheckFailure, ...]:
    """Run every check and return the failures (empty when consistent).

    ``itemised`` is False for the PITC summary layout (D-02), whose component charge lines
    (subsidy, FPA) are not meant to sum to Total Electricity Charges.
    """
    checks = (_charges_sum, *_CHECKS) if itemised else _CHECKS
    return tuple(failure for check in checks if (failure := check(bill)) is not None)
