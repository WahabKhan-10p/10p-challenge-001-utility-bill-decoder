"""Edge cases for the Level 2 calculators: missing data, partial seasons, credits, ties."""

from decimal import Decimal

import pytest

from bill_decoder.domain.calculators import compute_facts
from bill_decoder.domain.evidence import BillEvidence, HistoryRow, LatePaymentTier
from bill_decoder.domain.facts import BillContext, build_context
from bill_decoder.domain.formatting import join_words, pkr, units
from bill_decoder.domain.project import project_level1
from tests.fixtures import iesco_0004, kesc_0008


def _ctx(evidence: BillEvidence, bill_id: str = "KESC_0008") -> BillContext:
    return build_context(evidence, project_level1(evidence, bill_id=bill_id).bill)


def _answer(evidence: BillEvidence, qid: str, bill_id: str = "KESC_0008") -> str:
    return compute_facts(_ctx(evidence, bill_id), qid).answer


def _rows(*items: tuple[str, str | None, str | None, str | None]) -> list[HistoryRow]:
    return [
        HistoryRow(month=m, units=u, billed_amount=b, payment=p, status=None)
        for m, u, b, p in items
    ]


def _no_units() -> BillEvidence:
    return kesc_0008().model_copy(
        update={"billed_units": None, "meter_rows": [], "usage_history": []}
    )


@pytest.mark.parametrize("qid", ["Q5", "Q9"])
def test_without_current_units_comparisons_say_so(qid: str) -> None:
    assert "doesn't show this month's units" in _answer(_no_units(), qid)


def test_current_units_fall_back_to_history_row() -> None:
    evidence = kesc_0008().model_copy(update={"billed_units": None, "meter_rows": []})
    assert _ctx(evidence).current_units == Decimal(151)


def test_q2_current_month_above_peak() -> None:
    evidence = kesc_0008().model_copy(update={"billed_units": "500"})
    assert "which is higher than that peak" in _answer(evidence, "Q2")


def test_q5_missing_last_year_and_lower_usage() -> None:
    history = [h for h in kesc_0008().usage_history if h.month != "Apr-25"]
    assert "doesn't show April 2025" in _answer(
        kesc_0008().model_copy(update={"usage_history": history}), "Q5"
    )
    lower = kesc_0008().model_copy(update={"billed_units": "100"})
    assert _answer(lower, "Q5").startswith("No.")
    same = kesc_0008().model_copy(update={"billed_units": "141"})
    assert "exactly the same" in _answer(same, "Q5")


def test_q6_exactly_average_and_above_average() -> None:
    rows = _rows(("Mar-26", "100", None, None))
    evidence = kesc_0008().model_copy(update={"usage_history": rows, "billed_units": "100"})
    assert "exactly the average" in _answer(evidence, "Q6")
    assert "above that average" in _answer(iesco_0004(), "Q6", "IESCO_0004")


def test_q7_partial_and_missing_seasons() -> None:
    partial = _rows(("Jul-25", "200", None, None), ("Jan-26", "100", None, None))
    answer = _answer(kesc_0008().model_copy(update={"usage_history": partial}), "Q7")
    assert "partial comparison" in answer
    assert "100.0 more units per month in summer" in answer
    summer_only = _rows(("Jul-25", "200", None, None))
    assert "doesn't include both" in _answer(
        kesc_0008().model_copy(update={"usage_history": summer_only}), "Q7"
    )
    winter_heavy = _rows(("Jul-25", "50", None, None), ("Jan-26", "100", None, None))
    assert "50.0 fewer units" in _answer(
        kesc_0008().model_copy(update={"usage_history": winter_heavy}), "Q7"
    )


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        (("150", "120", "100"), "went down steadily"),
        (("100", "150", "120"), "mixed but ended higher"),
        (("150", "100", "120"), "mixed but ended lower"),
        (("100", "150", "100"), "ended where they started"),
    ],
)
def test_q9_directions(values: tuple[str, str, str], expected: str) -> None:
    rows = _rows(("Feb-26", values[0], None, None), ("Mar-26", values[1], None, None))
    evidence = kesc_0008().model_copy(update={"usage_history": rows, "billed_units": values[2]})
    assert expected in _answer(evidence, "Q9")


def test_q9_missing_month_says_so() -> None:
    rows = _rows(("Mar-26", "100", None, None))
    assert "doesn't show all of the last 3 months" in _answer(
        kesc_0008().model_copy(update={"usage_history": rows}), "Q9"
    )


def test_q1_negative_history_units_mean_net_metering() -> None:
    rows = _rows(("Mar-26", "-120", None, None))
    answer = _answer(kesc_0008().model_copy(update={"usage_history": rows}), "Q1")
    assert "negative units in its history (March 2026)" in answer


def test_q1_multiple_meter_rows_without_export_are_described() -> None:
    evidence = iesco_0004()
    two_rows = [*evidence.meter_rows, evidence.meter_rows[0]]
    answer = _answer(evidence.model_copy(update={"meter_rows": two_rows}), "Q1", "IESCO_0004")
    assert "standard connection" in answer


def test_q3_no_fpa_line_and_credit_with_multiple_lines() -> None:
    no_fpa = kesc_0008().model_copy(update={"charge_lines": []})
    assert "doesn't show a fuel price adjustment" in _answer(no_fpa, "Q3")
    lines = [*kesc_0008().charge_lines]
    lines[4] = lines[4].model_copy(update={"amount": "-300"})
    lines.append(lines[4].model_copy(update={"label": "FPA", "amount": "100"}))
    answer = _answer(kesc_0008().model_copy(update={"charge_lines": lines}), "Q3")
    assert "adjustment credit of -PKR 200.00 (made up of -PKR 300.00 and PKR 100.00)" in answer


def test_q4_without_any_late_amounts_and_with_tier_only_surcharge() -> None:
    none = kesc_0008().model_copy(
        update={"late_payment_tiers": [], "payable_after_due_date_amounts": []}
    )
    assert "doesn't show any late payment surcharge" in _answer(none, "Q4")
    tier = LatePaymentTier(label="After due date", surcharge="200", payable_amount=None)
    only = kesc_0008().model_copy(
        update={"late_payment_tiers": [tier], "payable_after_due_date_amounts": []}
    )
    assert _answer(only, "Q4") == (
        "If you pay late, the bill shows a surcharge of PKR 200.00 (After due date)."
    )


def test_q8_partial_unknown_and_credit_months() -> None:
    rows = _rows(
        ("Jan-26", "100", "2,000", "1,000"),
        ("Feb-26", "100", "1,500", None),
        ("Mar-26", "-50", "-300", None),
    )
    answer = _answer(kesc_0008().model_copy(update={"usage_history": rows}), "Q8")
    assert "Part payments: January 2026 (PKR 1,000.00 of PKR 2,000.00)." in answer
    assert "isn't printed for February 2026" in answer


def test_q8_without_payment_history() -> None:
    rows = _rows(("Mar-26", "100", None, None))
    assert "doesn't show a payment history" in _answer(
        kesc_0008().model_copy(update={"usage_history": rows}), "Q8"
    )


def test_q11_and_q12_without_a_usable_rate() -> None:
    evidence = kesc_0008().model_copy(update={"current_bill": "-5,000"})
    assert "doesn't show enough history" in _answer(evidence, "Q11")
    assert "can't estimate" in _answer(evidence, "Q12")


def test_q11_units_method_without_printed_bills() -> None:
    history = [h for h in kesc_0008().usage_history if h.billed_amount is None]
    answer = _answer(kesc_0008().model_copy(update={"usage_history": history}), "Q11")
    assert "PKR 3,553.41" in answer
    assert "payment history average" not in answer


def test_q12_without_last_month_bill_amount() -> None:
    history = [h for h in kesc_0008().usage_history if h.month != "03/26"]
    answer = _answer(kesc_0008().model_copy(update={"usage_history": history}), "Q12")
    assert "For comparison" not in answer


def test_formatting_helpers() -> None:
    assert pkr(Decimal("-0.5")) == "-PKR 0.50"
    assert units(Decimal("12.25")) == "12.3"
    assert join_words([]) == ""
