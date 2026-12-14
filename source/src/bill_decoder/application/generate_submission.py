"""Use case: fill both CSV templates for a folder of bills (FR-BAT-*, FR-ERR-03)."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from bill_decoder.application.answer_question import AnswerQuestion
from bill_decoder.application.extract_bill import BillReading, ExtractBill
from bill_decoder.domain.calculators import UNREADABLE_ANSWER
from bill_decoder.domain.errors import BillDecoderError, ConfigError
from bill_decoder.domain.level1 import Level1Bill, provider_from_bill_id

_log = logging.getLogger(__name__)

GENERIC_READ_ERROR = "This bill could not be read."
Row = list[str]
ImageLoader = Callable[[], bytes]


@dataclass(frozen=True)
class BillOutcome:
    """What happened to one bill in the batch."""

    bill_id: str
    reading: BillReading | None
    error: str | None = None
    error_kind: str | None = None


@dataclass(frozen=True)
class SubmissionResult:
    """Filled CSV rows (header first) and a per-bill report."""

    level1_rows: list[Row]
    level2_rows: list[Row]
    outcomes: Mapping[str, BillOutcome]
    answer_sources: Mapping[str, int] = field(default_factory=dict)

    @property
    def failed(self) -> list[str]:
        """Bill ids that could not be read."""
        return [bill_id for bill_id, o in self.outcomes.items() if o.reading is None]


def level1_cell(bill: Level1Bill) -> str:
    """One-line JSON for a level1.csv cell (the CSV writer handles quoting)."""
    return json.dumps(bill.to_json(), ensure_ascii=False, separators=(",", ":"))


def null_bill(bill_id: str) -> Level1Bill:
    """Schema-valid all-null bill for a failed read; provider comes from the file prefix."""
    return Level1Bill(provider=provider_from_bill_id(bill_id))


class GenerateSubmission:
    """Read every bill (concurrently), then answer every question, never leaving a cell empty."""

    def __init__(self, extract: ExtractBill, answer: AnswerQuestion, max_workers: int) -> None:
        self._extract = extract
        self._answer = answer
        self._workers = max(1, max_workers)

    def __call__(
        self,
        level1_template: Sequence[Row],
        level2_template: Sequence[Row],
        images: Mapping[str, ImageLoader],
        *,
        refresh: bool = False,
    ) -> SubmissionResult:
        """Return filled rows. Raises ConfigError only if no bill at all could be read."""
        bill_ids = [row[0] for row in level1_template[1:]]
        with ThreadPoolExecutor(self._workers) as pool:
            outcomes = dict(
                zip(
                    bill_ids,
                    pool.map(lambda b: self._read(b, images.get(b), refresh), bill_ids),
                    strict=True,
                )
            )
        if bill_ids and all(o.error_kind == ConfigError.__name__ for o in outcomes.values()):
            raise ConfigError("no API key and no cached evidence for any bill")
        level1_rows = [list(level1_template[0])] + [
            [bill_id, level1_cell(_bill_of(outcomes[bill_id]))] for bill_id in bill_ids
        ]
        level2_rows, sources = self._answer_rows(level2_template, outcomes)
        return SubmissionResult(level1_rows, level2_rows, outcomes, sources)

    def _read(self, bill_id: str, loader: ImageLoader | None, refresh: bool) -> BillOutcome:
        if loader is None:
            return BillOutcome(bill_id, None, "image file not found", "MissingImage")
        try:
            return BillOutcome(bill_id, self._extract(loader(), bill_id, refresh=refresh))
        except BillDecoderError as error:
            _log.warning("bill %s failed: %s (%s)", bill_id, type(error).__name__, error)
            return BillOutcome(bill_id, None, error.user_message, type(error).__name__)
        except Exception as error:  # noqa: BLE001  # one bad bill must never abort the whole CSV pair
            _log.exception("bill %s failed unexpectedly: %s", bill_id, type(error).__name__)
            return BillOutcome(bill_id, None, GENERIC_READ_ERROR, type(error).__name__)

    def _answer_rows(
        self, template: Sequence[Row], outcomes: Mapping[str, BillOutcome]
    ) -> tuple[list[Row], dict[str, int]]:
        body = list(template[1:])
        with ThreadPoolExecutor(self._workers) as pool:
            answers = list(pool.map(lambda row: self._answer_row(row, outcomes), body))
        sources: dict[str, int] = {}
        for _, source in answers:
            sources[source] = sources.get(source, 0) + 1
        rows = [list(template[0])] + [
            [*row[:3], text] for row, (text, _) in zip(body, answers, strict=True)
        ]
        return rows, sources

    def _answer_row(self, row: Row, outcomes: Mapping[str, BillOutcome]) -> tuple[str, str]:
        bill_id, question_id, question = row[0], row[1], row[2]
        outcome = outcomes.get(bill_id)
        if outcome is None or outcome.reading is None:
            return UNREADABLE_ANSWER, "unreadable"
        try:
            answer = self._answer.standard(outcome.reading.context, question_id, question)
        except Exception as error:  # noqa: BLE001  # a calculator bug must never leave a CSV cell empty
            _log.exception("answer %s/%s failed: %s", bill_id, question_id, type(error).__name__)
            return UNREADABLE_ANSWER, "unreadable"
        return answer.text, answer.source


def _bill_of(outcome: BillOutcome) -> Level1Bill:
    if outcome.reading is None:
        return null_bill(outcome.bill_id)
    return outcome.reading.projection.bill
