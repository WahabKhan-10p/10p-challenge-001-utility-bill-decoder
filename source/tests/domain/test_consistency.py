from dataclasses import replace
from datetime import date
from decimal import Decimal

from bill_decoder.domain.consistency import check_consistency
from bill_decoder.domain.level1 import Charge, Level1Bill
from bill_decoder.domain.project import project_level1
from tests.fixtures import iesco_0004, kesc_0008


def _kesc() -> Level1Bill:
    return project_level1(kesc_0008(), bill_id="KESC_0008").bill


def _names(bill: Level1Bill) -> list[str]:
    return [failure.check for failure in check_consistency(bill)]


def test_consistent_bills_pass_every_check() -> None:
    assert _names(_kesc()) == []
    summary_bill = project_level1(iesco_0004(), bill_id="IESCO_0004").bill
    assert check_consistency(summary_bill, itemised=False) == ()


def test_readings_that_dont_match_units_are_flagged() -> None:
    assert _names(replace(_kesc(), units_consumed=Decimal(150))) == ["readings_vs_units"]


def test_charge_lines_that_dont_sum_to_total_are_flagged() -> None:
    bill = replace(_kesc(), charges=(Charge("energy", Decimal(10)),))
    assert "charges_vs_total" in _names(bill)


def test_tax_lines_that_dont_sum_to_total_are_flagged() -> None:
    assert "taxes_vs_total" in _names(replace(_kesc(), total_taxes=Decimal(600)))


def test_current_bill_mismatch_is_flagged() -> None:
    assert _names(replace(_kesc(), current_bill=Decimal(4000))) == [
        "charges_plus_taxes_vs_current_bill"
    ]


def test_payable_after_below_within_is_flagged() -> None:
    bill = replace(_kesc(), payable_after_due_date=Decimal(3000))
    assert _names(bill) == ["payable_after_ge_within"]


def test_credit_bills_are_not_flagged_for_payable_order() -> None:
    bill = replace(_kesc(), payable_within_due_date=Decimal(-54770), payable_after_due_date=None)
    assert _names(bill) == []


def test_dates_out_of_order_are_flagged() -> None:
    assert _names(replace(_kesc(), reading_date=date(2026, 4, 30))) == ["date_order"]
    assert _names(replace(_kesc(), due_date=date(2026, 4, 1))) == ["date_order"]


def test_checks_never_change_values() -> None:
    bill = replace(_kesc(), units_consumed=Decimal(150))
    check_consistency(bill)
    assert bill.units_consumed == Decimal(150)
