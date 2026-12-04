"""Level 2 calculators about units consumed: Q2, Q5, Q6, Q7, Q9, Q10 (decision log D-10…D-20)."""

from __future__ import annotations

from collections.abc import Sequence
from decimal import ROUND_HALF_UP, Decimal

from bill_decoder.domain.dates import YearMonth
from bill_decoder.domain.facts import BillContext, Facts
from bill_decoder.domain.formatting import join_words, one_dp, percent, round1, units
from bill_decoder.domain.history import MonthRecord

NO_HISTORY = "The bill doesn't show a usage history, so I can't answer this from the bill."
NO_CURRENT = "The bill doesn't show this month's units clearly, so I can't compare."
_SUMMER = frozenset({6, 7, 8})
_WINTER = frozenset({12, 1, 2})
_RATIO_MIN, _RATIO_MAX = Decimal("0.5"), Decimal("2.0")
SEASON_MONTHS = 3
TREND_MONTHS = 3


def _mean(values: Sequence[Decimal]) -> Decimal:
    return sum(values, Decimal(0)) / len(values)


def _span(records: Sequence[MonthRecord]) -> str:
    return f"{records[0].month.label} to {records[-1].month.label}"


def _change(current: Decimal, reference: Decimal) -> str:
    """'10 more units (7.1% higher)' style comparison."""
    diff = current - reference
    if diff == 0:
        return "exactly the same"
    word, direction = ("more", "higher") if diff > 0 else ("fewer", "lower")
    if reference > 0:
        return (
            f"{units(abs(diff))} {word} units ({percent(abs(diff) / reference * 100)} {direction})"
        )
    return f"{units(abs(diff))} {word} units"


def q2_highest_month(ctx: BillContext) -> Facts:
    """D-12: argmax over the 12-month window, ties listed, current month mentioned."""
    window = ctx.history.window_with_units()
    if not window:
        return Facts("Q2", NO_HISTORY)
    top = max(r.units for r in window if r.units is not None)
    winners = [r.month.label for r in window if r.units == top]
    lead = (
        f"{winners[0]} had the highest consumption"
        if len(winners) == 1
        else f"{join_words(winners)} tied for the highest consumption"
    )
    text = f"{lead} in the 12 months before this bill, at {units(top)} units ({_span(window)})."
    current = ctx.current_units
    if current is not None:
        verdict = "higher than" if current > top else "not higher than"
        text += f" This bill's month used {units(current)} units, which is {verdict} that peak."
    return Facts("Q2", text)


def q5_same_month_last_year(ctx: BillContext) -> Facts:
    """D-15: this month vs bill_month - 12."""
    month, current = ctx.bill.bill_month, ctx.current_units
    if month is None or current is None:
        return Facts("Q5", NO_CURRENT)
    last_year = month.shift(-12)
    previous = ctx.history.units_for(last_year)
    if previous is None:
        return Facts(
            "Q5",
            f"The bill's history doesn't show {last_year.label}, so I can't compare this month "
            f"({units(current)} units) with the same month last year.",
        )
    verdict = "Yes" if current > previous else "No"
    return Facts(
        "Q5",
        f"{verdict}. {month.label} used {units(current)} units versus {units(previous)} units in "
        f"{last_year.label}: {_change(current, previous)}.",
    )


def q6_average(ctx: BillContext) -> Facts:
    """D-16: mean of the 12-month window; this month's difference and %."""
    window = ctx.history.window_with_units()
    if not window:
        return Facts("Q6", NO_HISTORY)
    average = _mean([r.units for r in window if r.units is not None])
    text = (
        f"Your average monthly consumption over the {len(window)} months from {_span(window)} "
        f"was {one_dp(average)} units."
    )
    current = ctx.current_units
    if current is not None:
        rounded = round1(average)
        text += f" This bill's {units(current)} units is {_compare_to_average(current, rounded)}."
    return Facts("Q6", text)


def _compare_to_average(current: Decimal, average: Decimal) -> str:
    diff = current - average
    if diff == 0:
        return "exactly the average"
    where = "above" if diff > 0 else "below"
    share = f" ({percent(abs(diff) / average * 100)})" if average > 0 else ""
    return f"{one_dp(abs(diff))} units{share} {where} that average"


def q7_summer_vs_winter(ctx: BillContext) -> Facts:
    """D-17: Jun-Aug vs Dec-Feb within the window; per-month averages and totals."""
    window = ctx.history.window_with_units()
    summer = [r for r in window if r.month.month in _SUMMER]
    winter = [r for r in window if r.month.month in _WINTER]
    if not summer or not winter:
        return Facts(
            "Q7",
            "The bill's 12-month history doesn't include both summer (June-August) and winter "
            "(December-February) months, so I can't compare them.",
        )
    s_avg, w_avg = round1(_mean(_units(summer))), round1(_mean(_units(winter)))
    s_total, w_total = sum(_units(summer), Decimal(0)), sum(_units(winter), Decimal(0))
    more = "more" if s_avg >= w_avg else "fewer"
    text = (
        f"You use about {one_dp(abs(s_avg - w_avg))} {more} units per month in summer than in "
        f"winter. Summer ({_labels(summer)}) averaged {one_dp(s_avg)} units a month "
        f"({units(s_total)} in total) and winter ({_labels(winter)}) averaged {one_dp(w_avg)} "
        f"({units(w_total)} in total)."
    )
    if len(summer) < SEASON_MONTHS or len(winter) < SEASON_MONTHS:
        text += " Only these months are in the history, so this is a partial comparison."
    return Facts("Q7", text)


def _units(records: Sequence[MonthRecord]) -> list[Decimal]:
    return [r.units for r in records if r.units is not None]


def _labels(records: Sequence[MonthRecord]) -> str:
    return join_words([r.month.label for r in records])


def q9_last_three_months(ctx: BillContext) -> Facts:
    """D-19: the bill month and the two months before it."""
    month, current = ctx.bill.bill_month, ctx.current_units
    if month is None or current is None:
        return Facts("Q9", NO_CURRENT)
    points = [*_series(ctx, [month.shift(-2), month.shift(-1)]), (month, current)]
    if len(points) < TREND_MONTHS:
        return Facts("Q9", "The bill doesn't show all of the last 3 months, so I can't tell.")
    values = [v for _, v in points]
    listing = join_words([f"{m.label} ({units(v)})" for m, v in points])
    text = (
        f"{_direction(values)} over the last 3 months including this bill's month: {listing}. "
        f"Overall that's {_change(values[-1], values[0])} from {points[0][0].label}."
    )
    return Facts("Q9", text)


def _series(ctx: BillContext, months: Sequence[YearMonth]) -> list[tuple[YearMonth, Decimal]]:
    found = [(m, ctx.history.units_for(m)) for m in months]
    return [(m, v) for m, v in found if v is not None]


def _direction(values: Sequence[Decimal]) -> str:
    first, middle, last = values
    if first < middle < last:
        return "Your units went up steadily"
    if first > middle > last:
        return "Your units went down steadily"
    return _MIXED[(last > first) - (last < first)]


_MIXED = {
    1: "Your units were mixed but ended higher",
    -1: "Your units were mixed but ended lower",
    0: "Your units ended where they started",
}


def q10_next_month(ctx: BillContext) -> Facts:
    """D-20: same month last year x (this month / same month last year); falls back to the
    12-month average when inputs are missing or the year-on-year ratio is an outlier."""
    month, window = ctx.bill.bill_month, ctx.history.window_with_units()
    if month is None or not window:
        return Facts("Q10", NO_HISTORY, is_estimate=True)
    average = round1(_mean(_units(window)))
    nxt = month.shift(1)
    seasonal = _seasonal_inputs(ctx, month)
    if seasonal is None:
        reason = "the bill doesn't show enough history to adjust for the season"
        return _average_estimate(nxt, window, average, reason)
    base, current, anchor = seasonal
    ratio = current / anchor
    if not _RATIO_MIN <= ratio <= _RATIO_MAX:
        reason = (
            f"this month ({units(current)} units) and the same month last year "
            f"({units(anchor)} units) differ too much to scale last year's figure reliably"
        )
        return _average_estimate(nxt, window, average, reason)
    ratio = ratio.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    estimate = (base * ratio).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    text = (
        f"Estimate: about {units(estimate)} units in {nxt.label}. Method: last year's "
        f"{nxt.shift(-12).label} usage ({units(base)} units) multiplied by {ratio}, which is how "
        f"this month compares with the same month last year ({units(current)} / {units(anchor)} "
        f"units). For reference, your 12-month average is {one_dp(average)} units."
    )
    return Facts("Q10", text, is_estimate=True)


def _seasonal_inputs(ctx: BillContext, month: YearMonth) -> tuple[Decimal, Decimal, Decimal] | None:
    """(next month last year, this month, this month last year), all positive, or None."""
    base = ctx.history.units_for(month.shift(-11))
    anchor = ctx.history.units_for(month.shift(-12))
    current = ctx.current_units
    if base is None or current is None or anchor is None or min(base, current, anchor) <= 0:
        return None
    return base, current, anchor


def _average_estimate(
    nxt: YearMonth, window: Sequence[MonthRecord], average: Decimal, reason: str
) -> Facts:
    rounded = average.quantize(Decimal(1), rounding=ROUND_HALF_UP)
    text = (
        f"Estimate: about {units(rounded)} units in {nxt.label}, which is your average over "
        f"{_span(window)} ({one_dp(average)} units). I used the plain average because {reason}."
    )
    return Facts("Q10", text, is_estimate=True)
