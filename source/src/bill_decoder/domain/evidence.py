"""BillEvidence: what the vision model transcribes from a bill (raw printed strings only).

The model never computes or reformats. Every value is the text as printed (or null), and
code turns it into numbers and dates. Field descriptions double as extraction instructions
because the JSON schema generated from this model is sent to the API as the output format.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ProviderCode = Literal["KE", "LESCO", "IESCO"]


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class PrintedLine(_Frozen):
    """One printed label/amount pair."""

    label: str = Field(description="Label exactly as printed, English part only.")
    amount: str | None = Field(
        description="Amount exactly as printed, incl. sign, commas, decimals and any CR suffix. "
        "null if blank or covered."
    )


class MeterRow(_Frozen):
    """One row of the meter readings table."""

    label: str | None = Field(description="Row label, e.g. 'Energy', 'Import Off Peak', 'Export'.")
    previous_reading: str | None
    current_reading: str | None
    units: str | None = Field(description="Units/kWh printed on this row.")


class HistoryRow(_Frozen):
    """One month of the usage/billing history."""

    month: str = Field(
        description="Month as printed WITH its year, e.g. 'Sep25', 'Apr-26', '03/26'. For a KE bar "
        "chart, combine the bar's month label with the year printed above that part of the chart."
    )
    units: str | None = Field(description="Units for that month as printed (may be negative).")
    billed_amount: str | None = Field(description="Bill amount for that month, if printed.")
    payment: str | None = Field(description="Payment amount for that month, if printed.")
    status: str | None = Field(description="Status code as printed (e.g. 'EX'), else null.")


class LatePaymentTier(_Frozen):
    """One late-payment tier (date window, surcharge, total payable)."""

    label: str = Field(description="Window as printed, e.g. 'Till 12-OCT-26', 'After 24-Apr'.")
    surcharge: str | None = Field(description="Late payment surcharge amount for this tier.")
    payable_amount: str | None = Field(description="Total amount payable in this tier.")


class BillEvidence(_Frozen):
    """Everything needed for Level 1 and Level 2, transcribed from one bill image."""

    is_electricity_bill: bool = Field(
        description="True only if the image is a KE, LESCO or IESCO electricity bill."
    )
    provider: ProviderCode | None = Field(description="KE (K-Electric), LESCO or IESCO.")
    tariff: str | None = Field(
        description="Tariff CODE exactly as printed (e.g. 'A1-R', 'A-1A(01)'), "
        "never the category text such as 'Domestic'."
    )
    sanctioned_load: str | None = Field(
        description="Value labelled Sanc Load / S.Load / San Load. Never Conn Load."
    )
    bill_month: str | None = Field(description="Bill month as printed, e.g. 'Apr-26', 'SEP 26'.")
    reading_date: str | None
    issue_date: str | None
    due_date: str | None = Field(description="Last date to pay without a late surcharge.")
    meter_rows: list[MeterRow] = Field(description="Every row of the meter readings table.")
    billed_units: str | None = Field(
        description="Headline units billed this month (e.g. KE 'Current Month 151 units', "
        "PITC UNITS column of the billed meter)."
    )
    charge_lines: list[PrintedLine] = Field(
        description="Itemised lines of the charges section (energy slabs, fixed, FCA/FPA, QTA, "
        "surcharges, rent, subsidy...) printed BEFORE the charges subtotal. Exclude subtotals, "
        "tax lines, balances and payments. Empty if the bill prints no itemised charges."
    )
    charges_subtotal: str | None = Field(
        description="Printed charges subtotal (e.g. KE 'Electricity Charges'), else null."
    )
    tax_lines: list[PrintedLine] = Field(
        description="Itemised lines of the taxes/duties section (Electricity Duty, Sales Tax, "
        "Income Tax, MUCT...). Exclude the subtotal. Empty if only a combined amount is printed."
    )
    taxes_subtotal: str | None = Field(
        description="Printed taxes subtotal (e.g. KE 'Taxes and Duties'), else null."
    )
    summary_lines: list[PrintedLine] = Field(
        description="LESCO/IESCO 'Bill Charges Breakdown' lines from BOTH columns, in printed "
        "order (Total Electricity Charges, Subsidies, Net Electricity Charges, Taxes, Current "
        "Bill, Arrears, Installment, Adjustments, W.E Credit, Lock Open Credit, Total FPA, "
        "Grand Total). Empty for KE."
    )
    current_bill: str | None = Field(
        description="This month's bill as printed (KE 'Electricity Charges for current month', "
        "PITC 'Current Bill')."
    )
    arrears: str | None = Field(
        description="Previous dues carried forward with printed sign (KE 'Previous Dues', "
        "PITC 'Arrears'). null if blank."
    )
    payable_within_due_date: str | None
    late_payment_tiers: list[LatePaymentTier]
    payable_after_due_date_amounts: list[str] = Field(
        description="Every printed 'payable after due date' total."
    )
    fpa_reference_month: str | None = Field(
        description="The month the FPA/FCA relates to, from its label (e.g. 'FCA :Feb-26') or the "
        "Urdu note translated (give month and year, e.g. 'Jul-26'). null if not printed."
    )
    net_metering_signals: list[str] = Field(
        description="Printed evidence of net metering / solar: 'NET METERING', customer type NM, "
        "Net Metering Benefit line, Export meter rows. Empty if none."
    )
    usage_history: list[HistoryRow] = Field(
        description="Every month of the usage/billing history, oldest first."
    )
    unreadable_fields: list[str] = Field(
        description="Names of fields left null because the value was covered, blurred or cut off."
    )
    notes: str | None = Field(
        description="Short layout notes (no personal data), e.g. 'phone photo, tilted'."
    )
