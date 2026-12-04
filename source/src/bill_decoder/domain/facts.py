"""Inputs and outputs of the Level 2 calculators."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from bill_decoder.domain.amounts import parse_amount
from bill_decoder.domain.evidence import BillEvidence
from bill_decoder.domain.history import History, normalise_history
from bill_decoder.domain.level1 import Level1Bill

QUESTION_IDS: tuple[str, ...] = tuple(f"Q{n}" for n in range(1, 13))


@dataclass(frozen=True, slots=True)
class LateTier:
    """A printed late-payment tier."""

    label: str
    surcharge: Decimal | None
    payable: Decimal | None


@dataclass(frozen=True, slots=True)
class BillContext:
    """Everything a calculator may use: the Level 1 bill plus Level 2 evidence."""

    bill: Level1Bill
    history: History
    net_metering_signals: tuple[str, ...] = ()
    meter_labels: tuple[str, ...] = ()
    fpa_reference_month: str | None = None
    late_tiers: tuple[LateTier, ...] = ()
    printed_total_fpa: Decimal | None = None

    @property
    def current_units(self) -> Decimal | None:
        """Units billed this month: Level 1 value, else the history row for the bill month."""
        if self.bill.units_consumed is not None:
            return self.bill.units_consumed
        month = self.bill.bill_month
        return self.history.units_for(month) if month else None


@dataclass(frozen=True, slots=True)
class Facts:
    """A calculator's result: the deterministic answer text and how it was produced.

    ``answer`` is complete and correct on its own (the template fallback). The phrasing
    model may reword it, but every number it uses must come from ``answer``.
    """

    question_id: str
    answer: str
    is_estimate: bool = False


def build_context(evidence: BillEvidence, bill: Level1Bill) -> BillContext:
    """Assemble the calculator context from transcribed evidence and the projected bill."""
    tiers = tuple(
        LateTier(
            label=" ".join(tier.label.split()),
            surcharge=parse_amount(tier.surcharge),
            payable=parse_amount(tier.payable_amount),
        )
        for tier in evidence.late_payment_tiers
    )
    return BillContext(
        bill=bill,
        history=normalise_history(evidence.usage_history, bill.bill_month),
        net_metering_signals=tuple(s.strip() for s in evidence.net_metering_signals if s.strip()),
        meter_labels=tuple(row.label for row in evidence.meter_rows if row.label),
        fpa_reference_month=evidence.fpa_reference_month,
        late_tiers=tiers,
        printed_total_fpa=_printed_total_fpa(evidence),
    )


def _printed_total_fpa(evidence: BillEvidence) -> Decimal | None:
    """The bill's own 'Total FPA' summary line, if printed (PITC bills)."""
    for line in evidence.summary_lines:
        if " ".join(line.label.lower().split()) == "total fpa":
            return parse_amount(line.amount)
    return None
