"""Pure presentation helpers for the web app (no Streamlit imports, unit-tested)."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence

from bill_decoder.domain.level1 import JsonLine, Level1Json

NOT_SHOWN = "Not shown on bill"
_MARKDOWN_SPECIAL = re.compile(r"([\\`*_{}\[\]()#+\-.!|>~<])")
_BILL_ID = re.compile(r"^(KESC|LESCO|IESCO)_\d{1,6}$", re.IGNORECASE)

_LABELS: Mapping[str, str] = {
    "provider": "Provider",
    "tariff": "Tariff",
    "sanctioned_load_kw": "Sanctioned load (kW)",
    "bill_month": "Bill month",
    "reading_date": "Reading date",
    "issue_date": "Issue date",
    "due_date": "Due date",
    "previous_reading": "Previous reading",
    "current_reading": "Current reading",
    "units_consumed": "Units consumed",
    "total_charges": "Total charges",
    "total_taxes": "Total taxes",
    "current_bill": "Current bill",
    "arrears": "Arrears",
    "payable_within_due_date": "Payable within due date",
    "payable_after_due_date": "Payable after due date",
}
SUMMARY_KEYS = ("current_bill", "payable_within_due_date", "payable_after_due_date", "due_date")
DETAIL_GROUPS: Mapping[str, Sequence[str]] = {
    "Connection": ("provider", "tariff", "sanctioned_load_kw", "bill_month"),
    "Dates": ("reading_date", "issue_date", "due_date"),
    "Meter readings": ("previous_reading", "current_reading", "units_consumed"),
    "Totals": (
        "total_charges",
        "total_taxes",
        "current_bill",
        "arrears",
        "payable_within_due_date",
        "payable_after_due_date",
    ),
}
_MONEY_KEYS = frozenset(
    {
        "total_charges",
        "total_taxes",
        "current_bill",
        "arrears",
        "payable_within_due_date",
        "payable_after_due_date",
    }
)


def label(key: str) -> str:
    """Human label for a Level 1 key."""
    return _LABELS.get(key, key.replace("_", " ").capitalize())


def display_value(key: str, value: object) -> str:
    """Format one Level 1 value for display; null becomes 'Not shown on bill'."""
    if value is None:
        return NOT_SHOWN
    if key in _MONEY_KEYS and isinstance(value, int | float):
        return f"PKR {value:,.2f}"
    if isinstance(value, int | float):
        return f"{value:,}"
    return str(value)


def detail_rows(level1: Level1Json, keys: Sequence[str]) -> list[dict[str, str]]:
    """Rows of (Field, Value) for a table."""
    return [{"Field": label(k), "Value": display_value(k, level1.get(k))} for k in keys]


def line_rows(lines: object) -> list[dict[str, str]]:
    """Rows of (Type, Amount) for the charges or taxes table."""
    if not isinstance(lines, list):
        return []
    rows: list[dict[str, str]] = []
    for line in lines:
        if isinstance(line, dict):
            rows.append(_line_row(line))
    return rows


def _line_row(line: JsonLine) -> dict[str, str]:
    amount = line.get("amount")
    shown = f"PKR {amount:,.2f}" if isinstance(amount, int | float) else NOT_SHOWN
    return {"Type": str(line.get("type", "")).replace("_", " "), "Amount": shown}


def escape_markdown(text: str) -> str:
    """Render model output as literal text (no links, no formatting) in Markdown widgets."""
    return _MARKDOWN_SPECIAL.sub(r"\\\1", text)


def bill_id_from_filename(filename: str | None) -> str:
    """Use the file stem as bill_id only when it matches the challenge naming; else 'upload'."""
    stem = (filename or "").rsplit(".", 1)[0]
    return stem.upper() if _BILL_ID.match(stem) else "upload"
