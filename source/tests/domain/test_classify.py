import pytest

from bill_decoder.domain.classify import classify_charge, classify_tax


@pytest.mark.parametrize(
    ("label", "expected"),
    [
        ("Fixed Charges", "fixed"),
        ("Variable Upto 100 Units (Protected)", "energy"),
        ("Cost of Electricity", "energy"),
        ("Energy Charges", "energy"),
        ("Off Peak Units", "energy"),
        ("FCA :Feb-26", "fpa"),
        ("Total FPA", "fpa"),
        ("Fuel Price Adjustment", "fpa"),
        ("Uniform Quarterly Adjustment", "quarterly_adjustment"),
        ("QTA", "quarterly_adjustment"),
        ("Additional Surcharge (PHL)", "surcharge"),
        ("F.C Surcharge", "surcharge"),
        ("Meter Rent", "meter_rent"),
        ("Service Rent", "meter_rent"),
        ("Subsidies", "subsidy"),
        ("Govt Relief", "subsidy"),
        ("Installment", "other"),
        ("Something new", "other"),
    ],
)
def test_classify_charge_maps_printed_labels_to_brief_types(label: str, expected: str) -> None:
    assert classify_charge(label) == expected


@pytest.mark.parametrize(
    ("label", "expected"),
    [
        ("Electricity Duty", "electricity_duty"),
        ("E.Duty", "electricity_duty"),
        ("ED", "electricity_duty"),
        ("ED ON FPA", "electricity_duty"),
        ("E.D. on FPA", "electricity_duty"),
        ("EXTRA TAX ON FPA", "other_tax"),
        ("EDUCATION CESS", "other_tax"),
        ("Sales Tax u/s 3(1)*", "gst"),
        ("GST on FPA", "gst"),
        ("Income Tax", "income_tax"),
        ("MUCT (KMC)", "municipal_tax"),
        ("Municipal Tax", "municipal_tax"),
        ("Further Tax", "other_tax"),
        ("Extra Tax", "other_tax"),
        ("TV Fee", "other_tax"),
        ("Fixed Charges", "other_tax"),  # classified by section, never moved to charges
    ],
)
def test_classify_tax_maps_printed_labels_to_brief_types(label: str, expected: str) -> None:
    assert classify_tax(label) == expected
