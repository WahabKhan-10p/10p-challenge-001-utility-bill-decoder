"""Level 2 calculators against values computed by hand from the training bills.

KESC_0008 window (D-10): April 2025 to March 2026 =
141, 138, 197, 239, 203, 176, 173, 187, 124, 96, 88, 115 (sum 1,877, mean 156.42); current 151.
"""

import pytest

from bill_decoder.domain.calculators import CALCULATORS, compute_facts
from bill_decoder.domain.evidence import BillEvidence, HistoryRow, MeterRow, PrintedLine
from bill_decoder.domain.facts import QUESTION_IDS, BillContext, build_context
from bill_decoder.domain.grounding import ungrounded_numbers
from bill_decoder.domain.project import project_level1
from tests.fixtures import iesco_0004, kesc_0008


def _ctx(evidence: BillEvidence, bill_id: str) -> BillContext:
    return build_context(evidence, project_level1(evidence, bill_id=bill_id).bill)


@pytest.fixture
def ke() -> BillContext:
    return _ctx(kesc_0008(), "KESC_0008")


@pytest.fixture
def iesco() -> BillContext:
    return _ctx(iesco_0004(), "IESCO_0004")


def _answer(ctx: BillContext, qid: str) -> str:
    return compute_facts(ctx, qid).answer


def test_every_question_has_a_calculator() -> None:
    assert tuple(CALCULATORS) == QUESTION_IDS


def test_q1_standard_connection_cites_single_meter(ke: BillContext) -> None:
    assert "standard connection" in _answer(ke, "Q1")
    assert "single meter" in _answer(ke, "Q1")


def test_q1_net_metering_cites_printed_evidence() -> None:
    evidence = kesc_0008().model_copy(
        update={
            "net_metering_signals": ["Customer Type NM"],
            "meter_rows": [
                MeterRow(
                    label="Export Off Peak", previous_reading=None, current_reading=None, units=None
                )
            ],
        }
    )
    answer = _answer(_ctx(evidence, "KESC_0004"), "Q1")
    assert "net-metered" in answer
    assert '"Customer Type NM"' in answer
    assert "Export Off Peak" in answer


def test_q2_highest_month_is_july_2025(ke: BillContext) -> None:
    answer = _answer(ke, "Q2")
    assert answer.startswith("July 2025 had the highest consumption")
    assert "239 units" in answer
    assert "151 units, which is not higher" in answer


def test_q2_lists_ties() -> None:
    rows = [
        HistoryRow(month=m, units="200", billed_amount=None, payment=None, status=None)
        for m in ("Jul-25", "Aug-25")
    ]
    answer = _answer(_ctx(kesc_0008().model_copy(update={"usage_history": rows}), "K"), "Q2")
    assert answer.startswith("July 2025 and August 2025 tied")


def test_q3_fpa_amount_and_reference_month(ke: BillContext, iesco: BillContext) -> None:
    assert "PKR 125.27" in _answer(ke, "Q3")
    assert "February 2026" in _answer(ke, "Q3")
    assert "PKR 267.00" in _answer(iesco, "Q3")
    assert "July 2026" in _answer(iesco, "Q3")


def test_q3_mentions_printed_total_fpa_when_it_includes_fpa_taxes() -> None:
    """Itemised LESCO: FPA line 193.60, but 'Total FPA' 231.50 adds GST/ED on FPA."""
    total_fpa = PrintedLine(label="TOTAL FPA", amount="231.5")
    evidence = kesc_0008().model_copy(update={"summary_lines": [total_fpa]})
    answer = _answer(_ctx(evidence, "KESC_0008"), "Q3")
    assert "PKR 125.27" in answer
    assert "Total FPA" in answer
    assert "PKR 231.50" in answer


def test_q3_lower_total_fpa_is_quoted_without_a_tax_claim() -> None:
    total_fpa = PrintedLine(label="Total  FPA", amount="100")
    evidence = kesc_0008().model_copy(update={"summary_lines": [total_fpa]})
    answer = _answer(_ctx(evidence, "KESC_0008"), "Q3")
    assert "Total FPA line shows PKR 100.00." in answer
    assert "taxes" not in answer


def test_q3_has_no_extra_sentence_when_total_fpa_equals_the_charge(iesco: BillContext) -> None:
    assert "Total FPA" not in _answer(iesco, "Q3")


def test_q3_says_when_month_is_not_printed() -> None:
    evidence = kesc_0008().model_copy(update={"fpa_reference_month": None})
    assert "doesn't state which month" in _answer(_ctx(evidence, "KESC_0008"), "Q3")


def test_q4_lists_tiers_and_extra(ke: BillContext) -> None:
    answer = _answer(ke, "Q4")
    assert "a surcharge of PKR 143.03 and a total of PKR 3,574.00" in answer
    assert "PKR 286.06" in answer
    assert "At most you would pay PKR 286.00 extra: PKR 3,716.00 instead of PKR 3,430.00" in answer


def test_q4_credit_bill_has_no_surcharge() -> None:
    evidence = kesc_0008().model_copy(update={"payable_within_due_date": "54770CR"})
    assert "No late payment surcharge applies" in _answer(_ctx(evidence, "LESCO_0005"), "Q4")


def test_q5_compares_with_april_2025(ke: BillContext) -> None:
    answer = _answer(ke, "Q5")
    assert answer.startswith("Yes.")
    assert "151 units versus 141 units in April 2025: 10 more units (7.1% higher)" in answer


def test_q6_average_and_comparison(ke: BillContext) -> None:
    answer = _answer(ke, "Q6")
    assert "12 months from April 2025 to March 2026 was 156.4 units" in answer
    assert "151 units is 5.4 units (3.5%) below that average" in answer


def test_q7_summer_vs_winter(ke: BillContext) -> None:
    answer = _answer(ke, "Q7")
    assert answer.startswith("You use about 110.3 more units per month in summer")
    assert "averaged 213.0 units a month (639 in total)" in answer
    assert "averaged 102.7 (308 in total)" in answer
    assert "partial" not in answer


def test_q8_ke_shows_only_three_months(ke: BillContext) -> None:
    answer = _answer(ke, "Q8")
    assert answer.startswith("Yes. The bill shows payments for 3 months")
    assert "aren't shown" in answer


def test_q8_lists_unpaid_and_partial_months(iesco: BillContext) -> None:
    answer = _answer(iesco, "Q8")
    assert answer.startswith("Not every bill.")
    assert "No payment is shown for July 2026 (bill PKR 566.00)" in answer


def test_q9_trend_up(ke: BillContext) -> None:
    answer = _answer(ke, "Q9")
    assert answer.startswith("Your units went up steadily")
    assert "February 2026 (88), March 2026 (115) and April 2026 (151)" in answer
    assert "63 more units (71.6% higher)" in answer


def test_q10_seasonal_estimate(ke: BillContext) -> None:
    facts = compute_facts(ke, "Q10")
    assert facts.is_estimate
    assert facts.answer.startswith("Estimate: about 148 units in May 2026")
    assert "(138 units) multiplied by 1.07" in facts.answer
    assert "12-month average is 156.4 units" in facts.answer


def test_q10_outlier_ratio_falls_back_to_average(iesco: BillContext) -> None:
    # 158 / 20 = 7.9 is outside 0.5-2.0, so the 12-month average (118.4) is used instead
    answer = _answer(iesco, "Q10")
    assert answer.startswith("Estimate: about 118 units in October 2026")
    assert "differ too much" in answer


def test_q10_missing_inputs_fall_back_to_average() -> None:
    evidence = kesc_0008().model_copy(update={"billed_units": None, "meter_rows": []})
    evidence = evidence.model_copy(
        update={"usage_history": [h for h in evidence.usage_history if h.month != "Apr-26"]}
    )
    answer = _answer(_ctx(evidence, "KESC_0008"), "Q10")
    assert "doesn't show enough history" in answer


def test_q11_ke_uses_units_times_rate(ke: BillContext) -> None:
    answer = _answer(ke, "Q11")
    assert answer.startswith("Estimate: set aside about PKR 3,553.41 a month")
    assert "PKR 22.72 per unit (PKR 3,430.24 / 151 units)" in answer
    assert "average PKR 2,713.46" in answer


def test_q11_pitc_averages_printed_bills(iesco: BillContext) -> None:
    # 215+1930+1971+1357+1415+2016+2665+3130+3634+894+566+3198 = 22991 / 12 = 1915.92
    assert _answer(iesco, "Q11").startswith("Estimate: set aside about PKR 1,915.92 a month")


def test_q12_last_month_times_rate(ke: BillContext) -> None:
    answer = _answer(ke, "Q12")
    assert answer.startswith("Estimate: roughly PKR 2,612.80")
    assert "bill printed for March 2026 was PKR 2,577.31" in answer


@pytest.mark.parametrize("qid", QUESTION_IDS)
def test_answers_without_history_say_so_instead_of_guessing(qid: str) -> None:
    evidence = kesc_0008().model_copy(
        update={
            "usage_history": [],
            "fpa_reference_month": None,
            "late_payment_tiers": [],
            "payable_after_due_date_amounts": [],
        }
    )
    answer = _answer(_ctx(evidence, "KESC_0008"), qid)
    assert answer  # never empty
    if qid in {"Q2", "Q5", "Q6", "Q7", "Q8", "Q10", "Q11", "Q12"}:
        assert "doesn't show" in answer or "doesn't include" in answer


@pytest.mark.parametrize("qid", QUESTION_IDS)
def test_template_answers_are_self_grounded(ke: BillContext, qid: str) -> None:
    answer = _answer(ke, qid)
    assert ungrounded_numbers(answer, answer) == frozenset()
