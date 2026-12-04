"""Validate filled CSVs against the templates and the Level 1 contract (FR-BAT-02…05)."""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from bill_decoder.domain.level1 import CHARGE_TYPES, LEVEL1_KEYS, PROVIDERS, TAX_TYPES

Row = Sequence[str]
ANSWER_COLUMN = 3
JSON_COLUMN = 1
_LONG_DIGITS = re.compile(r"\d{9,}")  # account/reference/CNIC-like numbers
_STRING_KEYS = {"provider", "tariff", "bill_month", "reading_date", "issue_date", "due_date"}
_LIST_KEYS = {"charges": CHARGE_TYPES, "taxes": TAX_TYPES}


@dataclass(frozen=True, slots=True)
class Check:
    """One validator check and its outcome."""

    name: str
    passed: bool
    detail: str = ""


def validate_submission(
    level1_template: Sequence[Row],
    level1_out: Sequence[Row],
    level2_template: Sequence[Row],
    level2_out: Sequence[Row],
) -> list[Check]:
    """Run every check. The submission is valid when all checks pass."""
    return [
        _same_keys("level1: header, row count, order and bill_id", level1_template, level1_out, 1),
        _same_keys(
            "level2: header, row count, order and question text", level2_template, level2_out, 3
        ),
        _no_empty("level1: no empty json cell", level1_out, JSON_COLUMN),
        _no_empty("level2: no empty answer cell", level2_out, ANSWER_COLUMN),
        _all_rows("level1: every json matches the 18-key schema", level1_out, _json_problem),
        _all_rows("level2: no personal-identifier-like numbers", level2_out, _answer_problem),
    ]


def _same_keys(name: str, template: Sequence[Row], out: Sequence[Row], width: int) -> Check:
    if list(template[:1]) != [list(r) for r in out[:1]]:
        return Check(name, False, "header differs from the template")
    if len(template) != len(out):
        return Check(name, False, f"{len(out) - 1} rows, template has {len(template) - 1}")
    for index, (expected, actual) in enumerate(zip(template, out, strict=True)):
        if list(expected[:width]) != list(actual[:width]):
            return Check(name, False, f"row {index} key columns differ")
    return Check(name, True, f"{len(out) - 1} rows")


def _no_empty(name: str, out: Sequence[Row], column: int) -> Check:
    empty = [row[0] for row in out[1:] if len(row) <= column or not row[column].strip()]
    return Check(name, not empty, f"empty for {', '.join(empty)}" if empty else "")


def _all_rows(name: str, out: Sequence[Row], problem: Callable[[Row], str | None]) -> Check:
    problems = [f"{row[0]}: {p}" for row in out[1:] if (p := problem(row)) is not None]
    return Check(name, not problems, "; ".join(problems[:5]))


def _json_problem(row: Row) -> str | None:
    try:
        data = json.loads(row[JSON_COLUMN])
    except json.JSONDecodeError, IndexError:
        return "not valid JSON"
    if not isinstance(data, dict) or tuple(data) != LEVEL1_KEYS:
        return "keys differ from the 18-key contract"
    return next((p for key, value in data.items() if (p := _value_problem(key, value))), None)


def _value_problem(key: str, value: object) -> str | None:
    if value is None:
        return None
    if key in _LIST_KEYS:
        return _lines_problem(key, value, _LIST_KEYS[key])
    if key in _STRING_KEYS:
        return _string_problem(key, value)
    return None if _is_number(value) else f"{key} must be a number"


def _is_number(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool)


def _string_problem(key: str, value: object) -> str | None:
    if not isinstance(value, str):
        return f"{key} must be a string"
    if key == "provider" and value not in PROVIDERS:
        return f"provider {value!r} not allowed"
    return f"{key} looks like an identifier" if _LONG_DIGITS.search(value) else None


def _lines_problem(key: str, value: object, allowed: frozenset[str]) -> str | None:
    if not isinstance(value, list):
        return f"{key} must be a list"
    return next((p for line in value if (p := _line_problem(key, line, allowed))), None)


def _line_problem(key: str, line: object, allowed: frozenset[str]) -> str | None:
    if not isinstance(line, dict) or set(line) != {"type", "amount"}:
        return f"{key} entries need exactly type and amount"
    if line["type"] not in allowed:
        return f"{key} type {line['type']!r} not allowed"
    return None if _is_number(line["amount"]) else f"{key} amount must be a number"


def _answer_problem(row: Row) -> str | None:
    answer = row[ANSWER_COLUMN] if len(row) > ANSWER_COLUMN else ""
    return "contains an identifier-like number" if _LONG_DIGITS.search(answer) else None
