from bill_decoder.domain.evidence import MeterRow, PrintedLine
from bill_decoder.domain.level1 import LEVEL1_KEYS
from bill_decoder.domain.project import project_level1
from tests.fixtures import iesco_0004, kesc_0008

KESC_0008_EXPECTED = {
    "provider": "KE",
    "tariff": "A1-R",
    "sanctioned_load_kw": 3,
    "bill_month": "2026-04",
    "reading_date": "2026-04-03",
    "issue_date": "2026-04-07",
    "due_date": "2026-04-21",
    "previous_reading": 8819,
    "current_reading": 8970,
    "units_consumed": 151,
    "charges": [
        {"type": "fixed", "amount": 900},
        {"type": "energy", "amount": 1054},
        {"type": "energy", "amount": 663.51},
        {"type": "quarterly_adjustment", "amount": 52.91},
        {"type": "fpa", "amount": 125.27},
        {"type": "surcharge", "amount": 64.93},
    ],
    "total_charges": 2860.62,
    "taxes": [
        {"type": "electricity_duty", "amount": 29.41},
        {"type": "gst", "amount": 520.21},
        {"type": "municipal_tax", "amount": 20},
    ],
    "total_taxes": 569.62,
    "current_bill": 3430.24,
    "arrears": -0.53,
    "payable_within_due_date": 3430,
    "payable_after_due_date": 3716,
}


def test_kesc_0008_projects_to_the_expected_level1_json() -> None:
    result = project_level1(kesc_0008(), bill_id="KESC_0008")
    assert result.bill.to_json() == KESC_0008_EXPECTED
    assert tuple(result.bill.to_json()) == LEVEL1_KEYS


def test_summary_layout_follows_decision_d02() -> None:
    data = project_level1(iesco_0004(), bill_id="IESCO_0004").bill.to_json()
    assert data["charges"] == [{"type": "subsidy", "amount": -3332}, {"type": "fpa", "amount": 267}]
    assert data["total_charges"] == 6102
    assert data["taxes"] == []
    assert data["total_taxes"] == 498
    assert data["current_bill"] == 3267
    assert data["arrears"] == 0
    assert data["payable_within_due_date"] == 3535
    assert data["payable_after_due_date"] == 3812
    assert data["tariff"] == "A-1A(01)"
    assert data["bill_month"] == "2026-09"
    assert data["due_date"] == "2026-10-08"


def test_zero_and_blank_charge_lines_are_skipped() -> None:
    evidence = kesc_0008().model_copy(
        update={
            "charge_lines": [
                PrintedLine(label="Meter Rent", amount="0.00"),
                PrintedLine(label="Fixed Charges", amount=None),
            ]
        }
    )
    assert project_level1(evidence, bill_id="KESC_0008").bill.charges == ()


def test_multiple_meter_rows_leave_readings_null_but_keep_billed_units() -> None:
    rows = [
        MeterRow(
            label="Import Off Peak", previous_reading="100", current_reading="900", units="800"
        ),
        MeterRow(label="Export Off Peak", previous_reading="50", current_reading="60", units="10"),
    ]
    evidence = kesc_0008().model_copy(update={"meter_rows": rows, "billed_units": "901"})
    bill = project_level1(evidence, bill_id="KESC_0004").bill
    assert bill.previous_reading is None
    assert bill.current_reading is None
    assert bill.units_consumed == 901


def test_category_text_is_never_returned_as_tariff() -> None:
    evidence = kesc_0008().model_copy(update={"tariff": "Domestic"})
    assert project_level1(evidence, bill_id="KESC_0008").bill.tariff is None


def test_provider_mismatch_uses_file_prefix_and_warns() -> None:
    evidence = kesc_0008().model_copy(update={"provider": "LESCO"})
    result = project_level1(evidence, bill_id="KESC_0008")
    assert result.bill.provider == "KE"
    assert any("provider" in warning for warning in result.warnings)


def test_unsigned_subsidy_in_itemised_charges_becomes_negative() -> None:
    lines = [PrintedLine(label="Govt Subsidy", amount="566")]
    evidence = kesc_0008().model_copy(update={"charge_lines": lines})
    charges = project_level1(evidence, bill_id="KESC_0008").bill.charges
    assert [(c.type, str(c.amount)) for c in charges] == [("subsidy", "-566")]


def test_credit_bill_keeps_negative_payable() -> None:
    evidence = kesc_0008().model_copy(
        update={
            "payable_within_due_date": "54770CR",
            "payable_after_due_date_amounts": [],
            "late_payment_tiers": [],
        }
    )
    bill = project_level1(evidence, bill_id="LESCO_0005").bill
    assert str(bill.payable_within_due_date) == "-54770"
    assert bill.payable_after_due_date is None


def test_unknown_bill_id_prefix_falls_back_to_evidence_provider() -> None:
    result = project_level1(kesc_0008(), bill_id="upload")
    assert result.bill.provider == "KE"
    assert result.warnings == ()
