"""Project transcribed BillEvidence onto the scored Level 1 bill.

All interpretation decisions from the spec's decision log live here, in code:
D-01 unsigned subsidies become negative, D-02 PITC summary breakdown mapping, D-03 multiple
meter rows, D-05 arrears with a suffix (via parse_amount), D-07 credit amounts keep their sign.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from decimal import Decimal

from bill_decoder.domain.amounts import parse_amount
from bill_decoder.domain.classify import classify_charge, classify_tax
from bill_decoder.domain.dates import parse_date, parse_year_month
from bill_decoder.domain.evidence import BillEvidence, PrintedLine
from bill_decoder.domain.level1 import (
    Charge,
    Level1Bill,
    Provider,
    Tax,
    provider_from_bill_id,
)

_TARIFF_CATEGORY_WORDS = re.compile(
    r"^(domestic|commercial|industrial|agricultur\w*|general|residential|protected|"
    r"unprotected|bulk|tube ?well)s?$",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class Projection:
    """The Level 1 bill plus warnings about choices made while projecting."""

    bill: Level1Bill
    warnings: tuple[str, ...] = ()
    itemised: bool = True


@dataclass(slots=True)
class _SummaryMapping:
    charges: list[Charge] = field(default_factory=list)
    total_charges: Decimal | None = None
    total_taxes: Decimal | None = None
    current_bill: Decimal | None = None
    arrears: Decimal | None = None


def project_level1(evidence: BillEvidence, bill_id: str) -> Projection:
    """Build the Level 1 bill from evidence. Never invents a value: unparseable means null."""
    provider, warnings = _provider(evidence, bill_id)
    previous, current = _readings(evidence)
    summary = _map_summary_lines(evidence.summary_lines)
    bill = Level1Bill(
        provider=provider,
        tariff=_tariff(evidence.tariff),
        sanctioned_load_kw=parse_amount(evidence.sanctioned_load),
        bill_month=parse_year_month(evidence.bill_month),
        reading_date=parse_date(evidence.reading_date),
        issue_date=parse_date(evidence.issue_date),
        due_date=parse_date(evidence.due_date),
        previous_reading=previous,
        current_reading=current,
        units_consumed=_units(evidence),
        charges=tuple(_itemised_charges(evidence.charge_lines) or summary.charges),
        total_charges=_first(parse_amount(evidence.charges_subtotal), summary.total_charges),
        taxes=tuple(_itemised_taxes(evidence.tax_lines)),
        total_taxes=_first(parse_amount(evidence.taxes_subtotal), summary.total_taxes),
        current_bill=_first(parse_amount(evidence.current_bill), summary.current_bill),
        arrears=_first(parse_amount(evidence.arrears), summary.arrears),
        payable_within_due_date=parse_amount(evidence.payable_within_due_date),
        payable_after_due_date=_highest_late_amount(evidence),
    )
    return Projection(bill=bill, warnings=tuple(warnings), itemised=bool(evidence.charge_lines))


def _first(*values: Decimal | None) -> Decimal | None:
    return next((value for value in values if value is not None), None)


def _provider(evidence: BillEvidence, bill_id: str) -> tuple[Provider | None, list[str]]:
    from_prefix = provider_from_bill_id(bill_id)
    if from_prefix is None:
        return evidence.provider, []
    warnings = []
    if evidence.provider is not None and evidence.provider != from_prefix:
        warnings.append(
            f"provider: image read as {evidence.provider}, file prefix says {from_prefix}; "
            "using the file prefix"
        )
    return from_prefix, warnings


def _tariff(raw: str | None) -> str | None:
    if raw is None:
        return None
    text = raw.strip()
    if not text or _TARIFF_CATEGORY_WORDS.match(text):
        return None  # a category word is not a tariff code (FR-L1-07)
    return text


def _readings(evidence: BillEvidence) -> tuple[Decimal | None, Decimal | None]:
    """D-03: readings only when exactly one meter row is printed."""
    if len(evidence.meter_rows) != 1:
        return None, None
    row = evidence.meter_rows[0]
    return parse_amount(row.previous_reading), parse_amount(row.current_reading)


def _units(evidence: BillEvidence) -> Decimal | None:
    billed = parse_amount(evidence.billed_units)
    if billed is not None or len(evidence.meter_rows) != 1:
        return billed
    return parse_amount(evidence.meter_rows[0].units)


def _nonzero_lines(lines: Sequence[PrintedLine]) -> list[tuple[str, Decimal]]:
    parsed = [(line.label, parse_amount(line.amount)) for line in lines]
    return [(label, amount) for label, amount in parsed if amount is not None and amount != 0]


def _charge(label: str, amount: Decimal) -> Charge:
    charge_type = classify_charge(label)
    if charge_type == "subsidy":
        amount = -abs(amount)  # D-01: subsidies are negative even when printed unsigned
    return Charge(type=charge_type, amount=amount)


def _itemised_charges(lines: Sequence[PrintedLine]) -> list[Charge]:
    return [_charge(label, amount) for label, amount in _nonzero_lines(lines)]


def _itemised_taxes(lines: Sequence[PrintedLine]) -> list[Tax]:
    return [Tax(type=classify_tax(label), amount=amount) for label, amount in _nonzero_lines(lines)]


_SUMMARY_IGNORED = re.compile(r"net electricity|grand total|deferred|outstanding|payable")


def _map_summary_lines(lines: Sequence[PrintedLine]) -> _SummaryMapping:
    """D-02: map a LESCO/IESCO 'Bill Charges Breakdown' onto Level 1 fields."""
    mapping = _SummaryMapping()
    for line in lines:
        label = " ".join(line.label.lower().split())
        amount = parse_amount(line.amount)
        if amount is None or _SUMMARY_IGNORED.search(label):
            continue
        _apply_summary_line(mapping, label, line.label, amount)
    return mapping


def _apply_summary_line(mapping: _SummaryMapping, label: str, raw: str, amount: Decimal) -> None:
    if label.startswith("total electricity"):
        mapping.total_charges = amount
    elif label.startswith("tax"):
        mapping.total_taxes = amount
    elif label.startswith("current bill"):
        mapping.current_bill = amount
    elif label.startswith("arrear"):
        mapping.arrears = amount
    elif amount != 0:
        mapping.charges.append(_charge(raw, amount))


def _highest_late_amount(evidence: BillEvidence) -> Decimal | None:
    raws = [*evidence.payable_after_due_date_amounts]
    raws += [tier.payable_amount for tier in evidence.late_payment_tiers if tier.payable_amount]
    amounts = [value for value in map(parse_amount, raws) if value is not None]
    return max(amounts) if amounts else None
