"""The scored Level 1 bill (brief §5): exactly 18 keys in a fixed order."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Literal, get_args

from bill_decoder.domain.amounts import to_json_number
from bill_decoder.domain.dates import YearMonth

ChargeType = Literal[
    "energy", "fixed", "fpa", "quarterly_adjustment", "surcharge", "meter_rent", "subsidy", "other"
]
TaxType = Literal["gst", "electricity_duty", "income_tax", "municipal_tax", "other_tax"]
Provider = Literal["KE", "LESCO", "IESCO"]

LEVEL1_KEYS: tuple[str, ...] = (
    "provider",
    "tariff",
    "sanctioned_load_kw",
    "bill_month",
    "reading_date",
    "issue_date",
    "due_date",
    "previous_reading",
    "current_reading",
    "units_consumed",
    "charges",
    "total_charges",
    "taxes",
    "total_taxes",
    "current_bill",
    "arrears",
    "payable_within_due_date",
    "payable_after_due_date",
)
CHARGE_TYPES: frozenset[str] = frozenset(get_args(ChargeType))
TAX_TYPES: frozenset[str] = frozenset(get_args(TaxType))
PROVIDERS: frozenset[str] = frozenset(get_args(Provider))

JsonScalar = str | int | float | None
JsonLine = dict[str, JsonScalar]
Level1Json = dict[str, JsonScalar | list[JsonLine]]


@dataclass(frozen=True, slots=True)
class Charge:
    """One line in the charges section."""

    type: ChargeType
    amount: Decimal


@dataclass(frozen=True, slots=True)
class Tax:
    """One line in the tax/government section."""

    type: TaxType
    amount: Decimal


@dataclass(frozen=True, slots=True)
class Level1Bill:
    """Typed Level 1 values; ``to_json`` gives the scored object."""

    provider: Provider | None = None
    tariff: str | None = None
    sanctioned_load_kw: Decimal | None = None
    bill_month: YearMonth | None = None
    reading_date: date | None = None
    issue_date: date | None = None
    due_date: date | None = None
    previous_reading: Decimal | None = None
    current_reading: Decimal | None = None
    units_consumed: Decimal | None = None
    charges: tuple[Charge, ...] = field(default_factory=tuple)
    total_charges: Decimal | None = None
    taxes: tuple[Tax, ...] = field(default_factory=tuple)
    total_taxes: Decimal | None = None
    current_bill: Decimal | None = None
    arrears: Decimal | None = None
    payable_within_due_date: Decimal | None = None
    payable_after_due_date: Decimal | None = None

    def to_json(self) -> Level1Json:
        """Return the 18-key JSON object in brief order."""
        num = to_json_number
        return {
            "provider": self.provider,
            "tariff": self.tariff,
            "sanctioned_load_kw": num(self.sanctioned_load_kw),
            "bill_month": self.bill_month.iso if self.bill_month else None,
            "reading_date": _iso(self.reading_date),
            "issue_date": _iso(self.issue_date),
            "due_date": _iso(self.due_date),
            "previous_reading": num(self.previous_reading),
            "current_reading": num(self.current_reading),
            "units_consumed": num(self.units_consumed),
            "charges": [{"type": c.type, "amount": num(c.amount)} for c in self.charges],
            "total_charges": num(self.total_charges),
            "taxes": [{"type": t.type, "amount": num(t.amount)} for t in self.taxes],
            "total_taxes": num(self.total_taxes),
            "current_bill": num(self.current_bill),
            "arrears": num(self.arrears),
            "payable_within_due_date": num(self.payable_within_due_date),
            "payable_after_due_date": num(self.payable_after_due_date),
        }


def _iso(value: date | None) -> str | None:
    return value.isoformat() if value else None


def provider_from_bill_id(bill_id: str) -> Provider | None:
    """Map the file prefix to a provider: KESC -> KE, LESCO, IESCO."""
    prefix = bill_id.split("_", 1)[0].upper()
    if prefix == "KESC":
        return "KE"
    if prefix == "LESCO":
        return "LESCO"
    if prefix == "IESCO":
        return "IESCO"
    return None
