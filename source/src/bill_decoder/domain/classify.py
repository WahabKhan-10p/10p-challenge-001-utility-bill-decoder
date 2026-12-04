"""Classify printed charge and tax labels into the brief's types (§5.4).

The section a line is printed in decides charge vs tax; these functions only pick the type
within that section. Rules are ordered: the first matching rule wins.
"""

from __future__ import annotations

import re

from bill_decoder.domain.level1 import ChargeType, TaxType

_CHARGE_RULES: tuple[tuple[ChargeType, re.Pattern[str]], ...] = (
    ("subsidy", re.compile(r"subsid|relief")),
    ("fpa", re.compile(r"\bf\.?p\.?a\b|\bf\.?c\.?a\b|fuel")),
    ("quarterly_adjustment", re.compile(r"quarterly|\bq\.?t\.?a\b")),
    ("surcharge", re.compile(r"surcharge|\bphl\b")),
    ("meter_rent", re.compile(r"\brent\b")),
    ("fixed", re.compile(r"fixed")),
    ("energy", re.compile(r"variable|energy|cost of electricity|units|peak")),
)

_TAX_RULES: tuple[tuple[TaxType, re.Pattern[str]], ...] = (
    # "ED", "E.D." alone or leading a label ("ED ON FPA"), but not words like "EDUCATION".
    ("electricity_duty", re.compile(r"electricity duty|\be\.?\s?duty\b|^e\.?d\.?(?:\s|$)")),
    ("income_tax", re.compile(r"income tax|\bi\.?\s?tax\b")),
    ("municipal_tax", re.compile(r"muct|\bkmc\b|municipal")),
    ("gst", re.compile(r"sales tax|\bg\.?s\.?t\b|\bs\.?\s?tax\b")),
)


def _normalise(label: str) -> str:
    return " ".join(label.lower().split())


def classify_charge(label: str) -> ChargeType:
    """Type of a line printed in the charges section."""
    text = _normalise(label)
    for charge_type, pattern in _CHARGE_RULES:
        if pattern.search(text):
            return charge_type
    return "other"


def classify_tax(label: str) -> TaxType:
    """Type of a line printed in the tax/government section."""
    text = _normalise(label)
    for tax_type, pattern in _TAX_RULES:
        if pattern.search(text):
            return tax_type
    return "other_tax"
