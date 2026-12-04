"""Registry of the 12 Level 2 calculators and the fixed fallback answers."""

from __future__ import annotations

from collections.abc import Callable, Mapping

from bill_decoder.domain.calc_billing import (
    q1_net_metering,
    q3_fuel_adjustment,
    q4_late_surcharges,
    q8_payments,
    q11_monthly_set_aside,
    q12_same_as_last_month,
)
from bill_decoder.domain.calc_usage import (
    q2_highest_month,
    q5_same_month_last_year,
    q6_average,
    q7_summer_vs_winter,
    q9_last_three_months,
    q10_next_month,
)
from bill_decoder.domain.facts import BillContext, Facts

Calculator = Callable[[BillContext], Facts]

CALCULATORS: Mapping[str, Calculator] = {
    "Q1": q1_net_metering,
    "Q2": q2_highest_month,
    "Q3": q3_fuel_adjustment,
    "Q4": q4_late_surcharges,
    "Q5": q5_same_month_last_year,
    "Q6": q6_average,
    "Q7": q7_summer_vs_winter,
    "Q8": q8_payments,
    "Q9": q9_last_three_months,
    "Q10": q10_next_month,
    "Q11": q11_monthly_set_aside,
    "Q12": q12_same_as_last_month,
}

UNREADABLE_ANSWER = (
    "I couldn't read this bill reliably, so I can't answer this question from it. "
    "No values have been guessed."
)


def compute_facts(ctx: BillContext, question_id: str) -> Facts:
    """Run the calculator for one of Q1..Q12."""
    return CALCULATORS[question_id](ctx)
