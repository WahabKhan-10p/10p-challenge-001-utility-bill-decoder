"""Evidence fixtures transcribed by hand from the training bills (no PII)."""

from __future__ import annotations

from bill_decoder.domain.evidence import (
    BillEvidence,
    HistoryRow,
    LatePaymentTier,
    MeterRow,
    PrintedLine,
)


def _line(label: str, amount: str | None) -> PrintedLine:
    return PrintedLine(label=label, amount=amount)


def _hist(
    month: str,
    units: str | None,
    billed: str | None = None,
    paid: str | None = None,
    status: str | None = None,
) -> HistoryRow:
    return HistoryRow(month=month, units=units, billed_amount=billed, payment=paid, status=status)


def kesc_0008() -> BillEvidence:
    """KE itemised layout (train bill KESC_0008)."""
    bars = ["141", "138", "197", "239", "203", "176", "173", "187", "124", "96", "88", "115"]
    months = [
        "Apr-25",
        "May-25",
        "Jun-25",
        "Jul-25",
        "Aug-25",
        "Sep-25",
        "Oct-25",
        "Nov-25",
        "Dec-25",
        "Jan-26",
        "Feb-26",
        "Mar-26",
    ]
    history = [_hist(m, u) for m, u in zip(months, bars, strict=True)]
    history += [_hist("Apr-26", "151")]
    history += [
        _hist("01/26", None, "2,780.55", "2780.00"),
        _hist("02/26", None, "2,782.51", "2783.00"),
        _hist("03/26", None, "2,577.31", "2577.00"),
    ]
    return BillEvidence(
        is_electricity_bill=True,
        provider="KE",
        tariff="A1-R",
        sanctioned_load="3",
        bill_month="Apr-26",
        reading_date="03-Apr-26",
        issue_date="07-Apr-2026",
        due_date="21st Apr 2026",
        meter_rows=[
            MeterRow(label="Energy", previous_reading="8819", current_reading="8970", units="151")
        ],
        billed_units="151",
        charge_lines=[
            _line("Fixed Charges", "900.00"),
            _line("Variable Upto 100 Units (Protected)", "1,054.00"),
            _line("Variable Upto 200 Units (Protected)", "663.51"),
            _line("Uniform Quarterly Adjustment", "52.91"),
            _line("FCA :Feb-26", "125.27"),
            _line("Additional Surcharge (PHL)", "64.93"),
        ],
        charges_subtotal="2,860.62",
        tax_lines=[
            _line("Electricity Duty", "29.41"),
            _line("Sales Tax u/s 3(1)*", "520.21"),
            _line("MUCT (KMC)", "20.00"),
        ],
        taxes_subtotal="569.62",
        summary_lines=[],
        current_bill="3,430.24",
        arrears="-0.53",
        payable_within_due_date="3,430",
        late_payment_tiers=[
            LatePaymentTier(
                label="Till 22-Apr - 24-Apr", surcharge="143.03", payable_amount="3,574"
            ),
            LatePaymentTier(label="After 24-Apr", surcharge="286.06", payable_amount="3,716"),
        ],
        payable_after_due_date_amounts=["3,574", "3,716"],
        fpa_reference_month="Feb-26",
        net_metering_signals=[],
        usage_history=history,
        unreadable_fields=[],
        notes="scanned render",
    )


def iesco_0004() -> BillEvidence:
    """PITC summary layout (train bill IESCO_0004)."""
    rows = [
        ("Sep25", "20", "215", "215", None),
        ("Oct25", "163", "1930", "1930", None),
        ("Nov25", "148", "1971", "1971", None),
        ("Dec25", "102", "1357", "1357", None),
        ("Jan26", "105", "1415", "1415", "EX"),
        ("Feb26", "116", "2016", "2016", None),
        ("Mar26", "104", "2665", "2665", "EX"),
        ("Apr26", "133", "3130", "3130", "EX"),
        ("May26", "176", "3634", "3634", "EX"),
        ("Jun26", "197", "894", "3600", None),
        ("Jul26", "110", "566", "0", None),
        ("Aug26", "47", "3198", "3198", None),
    ]
    return BillEvidence(
        is_electricity_bill=True,
        provider="IESCO",
        tariff="A-1A(01)",
        sanctioned_load="3",
        bill_month="SEP 26",
        reading_date="25 SEP 26",
        issue_date="26 SEP 26",
        due_date="08 OCT 26",
        meter_rows=[
            MeterRow(label=None, previous_reading="9301", current_reading="9459", units="158")
        ],
        billed_units="158",
        charge_lines=[],
        charges_subtotal=None,
        tax_lines=[],
        taxes_subtotal=None,
        summary_lines=[
            _line("Total Electricity Charges", "6102"),
            _line("Subsidies", "3332"),
            _line("Net Electricity Charges 84.76 %", "2770"),
            _line("Taxes 15.24 %", "498"),
            _line("Current Bill", "3267"),
            _line("Arrears", "0"),
            _line("Installment", "0"),
            _line("Adjustments", "0"),
            _line("W.E Credit", "0"),
            _line("Lock Open Credit", "0"),
            _line("Total FPA", "267"),
            _line("Grand Total", "3535"),
        ],
        current_bill=None,
        arrears=None,
        payable_within_due_date="3535",
        late_payment_tiers=[
            LatePaymentTier(label="Till 12-OCT-26", surcharge="139", payable_amount="3,674"),
            LatePaymentTier(label="After 12-OCT-26", surcharge="277", payable_amount="3,812"),
        ],
        payable_after_due_date_amounts=["3,674", "3,812"],
        fpa_reference_month="Jul-26",
        net_metering_signals=[],
        usage_history=[_hist(*row) for row in rows],
        unreadable_fields=[],
        notes="screenshot",
    )
