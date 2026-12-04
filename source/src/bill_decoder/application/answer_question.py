"""Use case: answer a question about a bill (the 12 standard intents plus free-form)."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Literal

from bill_decoder.domain.calculators import compute_facts
from bill_decoder.domain.errors import BillDecoderError
from bill_decoder.domain.facts import QUESTION_IDS, BillContext, Facts
from bill_decoder.domain.grounding import ungrounded_numbers
from bill_decoder.domain.level1 import Level1Json
from bill_decoder.ports import AnswerPhraser

MAX_QUESTION_CHARS = 500
MAX_ANSWER_CHARS = 1200
_log = logging.getLogger(__name__)

AnswerSource = Literal["phrased", "template", "general", "unsupported"]

# Ordered most specific first; the first matching intent wins.
_INTENTS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("Q12", re.compile(r"same units as last month|same as last month")),
    ("Q10", re.compile(r"next month|expect")),
    ("Q9", re.compile(r"last (3|three) months|gone up or down|trend")),
    ("Q5", re.compile(r"same month last year|last year")),
    ("Q7", re.compile(r"summer|winter|season")),
    ("Q1", re.compile(r"net[- ]?meter|solar")),
    ("Q3", re.compile(r"fuel|\bfpa\b|\bfca\b")),
    ("Q4", re.compile(r"\blate\b|surcharge|after (the )?due|on time")),
    ("Q8", re.compile(r"paying every|paid|payments?\b|missed")),
    ("Q11", re.compile(r"set aside|spread|evenly|budget")),
    ("Q6", re.compile(r"average")),
    ("Q2", re.compile(r"highest|most units|peak month|maximum")),
)

UNSUPPORTED_ANSWER = (
    "I can answer questions about what's printed on this bill: amounts, dates, units, charges, "
    "taxes, fuel adjustment, late surcharges and the usage and payment history."
)


@dataclass(frozen=True, slots=True)
class Answer:
    """An answer and how it was produced."""

    text: str
    source: AnswerSource
    question_id: str | None = None


def route_question(question: str) -> str | None:
    """Match a free-form question to one of the 12 standard intents."""
    text = question.lower()
    return next((qid for qid, pattern in _INTENTS if pattern.search(text)), None)


class AnswerQuestion:
    """Compute facts in code; optionally let the phrasing model reword them under a guard."""

    def __init__(self, phraser: AnswerPhraser | None) -> None:
        self._phraser = phraser

    def standard(self, ctx: BillContext, question_id: str, question: str) -> Answer:
        """Answer one of Q1..Q12 (used for level2.csv)."""
        facts = compute_facts(ctx, question_id)
        return self._phrase_or_template(question, facts)

    def free_form(self, ctx: BillContext, level1: Level1Json, question: str) -> Answer:
        """Answer a user's typed question (the app)."""
        question = question.strip()[:MAX_QUESTION_CHARS]
        question_id = route_question(question)
        if question_id is not None:
            return self.standard(ctx, question_id, question)
        return self._general(ctx, level1, question)

    def _phrase_or_template(self, question: str, facts: Facts) -> Answer:
        template = Answer(facts.answer, "template", facts.question_id)
        if self._phraser is None:
            return template
        for _attempt in range(2):  # one regeneration, then the template (FR-L2-03)
            text = self._try_phrase(question, facts.answer)
            if text is not None and _acceptable(text, facts):
                return Answer(text, "phrased", facts.question_id)
        return template

    def _try_phrase(self, question: str, source: str) -> str | None:
        if self._phraser is None:  # pragma: no cover - guarded by the caller
            return None
        try:
            return self._phraser.phrase(question, source).strip()
        except BillDecoderError as error:
            _log.warning("phrasing failed, using template: %s", type(error).__name__)
            return None

    def _general(self, ctx: BillContext, level1: Level1Json, question: str) -> Answer:
        if self._phraser is None:
            return Answer(UNSUPPORTED_ANSWER, "unsupported")
        sheet = facts_sheet(ctx, level1)
        text = self._try_phrase(question, sheet)
        if text and not ungrounded_numbers(text, sheet) and len(text) <= MAX_ANSWER_CHARS:
            return Answer(text, "general")
        return Answer(UNSUPPORTED_ANSWER, "unsupported")


def _acceptable(text: str, facts: Facts) -> bool:
    if not text or len(text) > MAX_ANSWER_CHARS:
        return False
    if ungrounded_numbers(text, facts.answer):
        return False
    return not facts.is_estimate or "estimate" in text.lower()


def facts_sheet(ctx: BillContext, level1: Level1Json) -> str:
    """Everything known about the bill, as text, for grounded free-form answers."""
    lines = [f"{key}: {value}" for key, value in level1.items()]
    lines += [f"{qid}: {compute_facts(ctx, qid).answer}" for qid in QUESTION_IDS]
    return "\n".join(lines)
