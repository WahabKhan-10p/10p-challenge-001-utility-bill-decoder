"""Level 2 calculators about the connection and money: Q1, Q3, Q4, Q8, Q11, Q12 (D-11…D-22)."""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal

from bill_decoder.domain.dates import parse_year_month
from bill_decoder.domain.facts import BillContext, Facts, LateTier
from bill_decoder.domain.formatting import join_words, pkr, round1, round2, units
from bill_decoder.domain.history import MonthRecord

PAYMENT_TOLERANCE_PKR = Decimal("1")
MIN_BILLS_FOR_AVERAGE = 6
_EXPORT_WORDS = ("export", "import", "net meter", "solar")
_MAX_QUOTED_SIGNALS = 3
_MAX_SIGNAL_CHARS = 40


def q1_net_metering(ctx: BillContext) -> Facts:
    """D-11: net-metered if the bill prints any net-metering evidence; cite it."""
    evidence = _net_metering_evidence(ctx)
    if evidence:
        return Facts(
            "Q1",
            "This appears to be a net-metered (solar) connection. "
            f"The bill shows {join_words(evidence)}.",
        )
    rows = len(ctx.meter_labels) or 1
    meter_text = "a single meter reading row" if rows == 1 else f"{rows} meter reading rows"
    return Facts(
        "Q1",
        "This looks like a standard connection, not net-metered. The bill shows "
        f"{meter_text} with no export readings, no net-metering label or benefit line, "
        "and no negative units in its history.",
    )


def _net_metering_evidence(ctx: BillContext) -> list[str]:
    found = [f'"{signal[:_MAX_SIGNAL_CHARS]}"' for signal in ctx.net_metering_signals][
        :_MAX_QUOTED_SIGNALS
    ]
    meters = [label for label in ctx.meter_labels if any(w in label.lower() for w in _EXPORT_WORDS)]
    if meters:
        found.append(f"import/export meter rows ({join_words(meters[:4])})")
    negative = [r.month.label for r in ctx.history.records if r.units is not None and r.units < 0]
    if negative:
        found.append(f"negative units in its history ({join_words(negative[:3])})")
    return found


def q3_fuel_adjustment(ctx: BillContext) -> Facts:
    """D-13: sum of fpa lines and the reference month as printed (or translated)."""
    amounts = [c.amount for c in ctx.bill.charges if c.type == "fpa"]
    if not amounts:
        return Facts(
            "Q3", "The bill doesn't show a fuel price adjustment (FPA/FCA) charge this month."
        )
    total = sum(amounts, Decimal(0))
    kind = "charge" if total >= 0 else "credit"
    text = f"You are being charged a fuel price adjustment {kind} of {pkr(total)}"
    if len(amounts) > 1:
        text += f" (made up of {join_words([pkr(a) for a in amounts])})"
    month = parse_year_month(ctx.fpa_reference_month)
    if month is not None:
        text += f". It relates to fuel costs for {month.label}, as stated on the bill."
    else:
        text += ". The bill doesn't state which month this adjustment relates to."
    printed = ctx.printed_total_fpa
    if printed is not None and printed != total:
        text += (
            f" The bill's Total FPA line shows {pkr(printed)}, which also includes the taxes "
            "charged on the fuel adjustment."
            if printed > total
            else f" The bill's Total FPA line shows {pkr(printed)}."
        )
    return Facts("Q3", text)


def q4_late_surcharges(ctx: BillContext) -> Facts:
    """D-14: printed LPS tiers, payable-after amounts and the extra cost."""
    within, after = ctx.bill.payable_within_due_date, ctx.bill.payable_after_due_date
    if within is not None and within <= 0:
        return Facts(
            "Q4",
            f"No late payment surcharge applies: the amount payable is {pkr(within)}, "
            "so there is nothing to pay late.",
        )
    tiers = [t for t in ctx.late_tiers if t.surcharge or t.payable]
    if not tiers and after is None:
        return Facts("Q4", "The bill doesn't show any late payment surcharge amounts.")
    parts = [_tier_text(t) for t in tiers]
    text = f"If you pay late, the bill shows {join_words(parts)}." if parts else ""
    if within is not None and after is not None:
        text += (
            f" At most you would pay {pkr(after - within)} extra: {pkr(after)} instead of "
            f"{pkr(within)} by the due date."
        )
    return Facts("Q4", text.strip())


def _tier_text(tier: LateTier) -> str:
    pieces = []
    if tier.surcharge is not None:
        pieces.append(f"a surcharge of {pkr(tier.surcharge)}")
    if tier.payable is not None:
        pieces.append(f"a total of {pkr(tier.payable)}")
    return f"{' and '.join(pieces)} ({tier.label})"


def q8_payments(ctx: BillContext) -> Facts:
    """D-18: compare each month's printed payment with its bill."""
    rows = [r for r in ctx.history.window() if r.billed is not None or r.paid is not None]
    if not rows:
        return Facts("Q8", "The bill doesn't show a payment history, so I can't check this.")
    unpaid = [r for r in rows if _status(r) == "unpaid"]
    partial = [r for r in rows if _status(r) == "partial"]
    unknown = [r for r in rows if _status(r) == "unknown"]
    span = f"{rows[0].month.label} to {rows[-1].month.label}"
    scope = f"The bill shows payments for {len(rows)} months ({span})"
    if not unpaid and not partial and not unknown:
        text = f"Yes. {scope}, and every bill was paid in full."
    else:
        text = f"Not every bill. {scope}. " + _gaps(unpaid, partial, unknown)
    if len(rows) < MIN_BILLS_FOR_AVERAGE:
        text += " Payments for the other months aren't shown on this bill."
    text += " Each month's payment is compared with the bill on the same row."
    return Facts("Q8", text)


def _status(record: MonthRecord) -> str:
    billed, paid = record.billed, record.paid
    if billed is not None and billed <= 0:
        return "paid"  # credit month: nothing was due
    if billed is None or paid is None:
        return "unknown"
    if paid >= billed - PAYMENT_TOLERANCE_PKR:
        return "paid"
    return "unpaid" if paid == 0 else "partial"


def _gaps(
    unpaid: Sequence[MonthRecord], partial: Sequence[MonthRecord], unknown: Sequence[MonthRecord]
) -> str:
    sentences = []
    if unpaid:
        listing = join_words(
            [f"{r.month.label} (bill {pkr(r.billed or Decimal(0))})" for r in unpaid]
        )
        sentences.append(f"No payment is shown for {listing}.")
    if partial:
        listing = join_words(
            [
                f"{r.month.label} ({pkr(r.paid or Decimal(0))} of {pkr(r.billed or Decimal(0))})"
                for r in partial
            ]
        )
        sentences.append(f"Part payments: {listing}.")
    if unknown:
        listing = join_words([r.month.label for r in unknown])
        sentences.append(f"The bill or payment amount isn't printed for {listing}.")
    return " ".join(sentences)


def _effective_rate(ctx: BillContext) -> Decimal | None:
    current_bill, current_units = ctx.bill.current_bill, ctx.current_units
    if current_bill is None or current_units is None or current_units <= 0 or current_bill <= 0:
        return None
    return round2(current_bill / current_units)


def _rate_text(ctx: BillContext, rate: Decimal) -> str:
    bill, used = ctx.bill.current_bill or Decimal(0), ctx.current_units or Decimal(0)
    return f"{pkr(rate)} per unit ({pkr(bill)} / {units(used)} units)"


def q11_monthly_set_aside(ctx: BillContext) -> Facts:
    """D-21: mean of the printed monthly bills; else units x this bill's effective rate."""
    billed = [r.billed for r in ctx.history.window() if r.billed is not None]
    if len(billed) >= MIN_BILLS_FOR_AVERAGE:
        mean = round2(sum(billed, Decimal(0)) / len(billed))
        return Facts(
            "Q11",
            f"Estimate: set aside about {pkr(mean)} a month. That's the average of the "
            f"{len(billed)} monthly bills shown in the history (total "
            f"{pkr(sum(billed, Decimal(0)))}).",
            is_estimate=True,
        )
    return _set_aside_from_units(ctx, billed)


def _set_aside_from_units(ctx: BillContext, billed: Sequence[Decimal]) -> Facts:
    window = [r.units for r in ctx.history.window_with_units() if r.units is not None]
    rate = _effective_rate(ctx)
    if not window or rate is None:
        return Facts("Q11", "The bill doesn't show enough history to estimate this.", True)
    avg_units = round1(sum(window, Decimal(0)) / len(window))
    estimate = round2(avg_units * rate)
    text = (
        f"Estimate: set aside about {pkr(estimate)} a month. Method: your average of "
        f"{units(avg_units)} units a month over the {len(window)} months shown, multiplied by "
        f"this bill's average rate of {_rate_text(ctx, rate)}."
    )
    if billed:
        shown = round2(sum(billed, Decimal(0)) / len(billed))
        text += f" The {len(billed)} bills printed in the payment history average {pkr(shown)}."
    return Facts("Q11", text, is_estimate=True)


def q12_same_as_last_month(ctx: BillContext) -> Facts:
    """D-22: last month's units x this bill's effective rate; quote last month's bill if shown."""
    month, rate = ctx.bill.bill_month, _effective_rate(ctx)
    last = ctx.history.get(month.shift(-1)) if month else None
    if last is None or last.units is None or rate is None:
        return Facts(
            "Q12",
            "The bill doesn't show last month's units together with this month's bill and "
            "units, so I can't estimate this.",
            is_estimate=True,
        )
    estimate = round2(last.units * rate)
    text = (
        f"Estimate: roughly {pkr(estimate)}. Method: last month's {units(last.units)} units "
        f"({last.month.label}) multiplied by this bill's average rate of {_rate_text(ctx, rate)}. "
        "Slab rates and fixed charges mean the real bill could differ."
    )
    if last.billed is not None:
        text += f" For comparison, the bill printed for {last.month.label} was {pkr(last.billed)}."
    return Facts("Q12", text, is_estimate=True)
