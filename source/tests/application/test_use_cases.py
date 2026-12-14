import hashlib
import json

import pytest

from bill_decoder.application.answer_question import (
    UNSUPPORTED_ANSWER,
    AnswerQuestion,
    route_question,
)
from bill_decoder.application.csv_validator import validate_submission
from bill_decoder.application.extract_bill import BillReading, ExtractBill
from bill_decoder.application.generate_submission import GenerateSubmission
from bill_decoder.domain.calculators import UNREADABLE_ANSWER
from bill_decoder.domain.errors import (
    ConfigError,
    ImageRejectedError,
    ModelUnavailableError,
    NotABillError,
)
from bill_decoder.domain.facts import QUESTION_IDS
from tests.fakes import FakeExtractor, FakePreparer, MemoryCache, ScriptedPhraser
from tests.fixtures import iesco_0004, kesc_0008

KE_BYTES, IESCO_BYTES, BROKEN_BYTES = b"ke-image", b"iesco-image", b"unreadable"
QUESTIONS = {
    "Q1": "Is this a net-metered (solar) connection or a standard connection? How did you tell?",
    "Q2": "Which month in the last 12 months had the highest units consumed?",
    "Q3": "How much fuel adjustment am I being charged (shown as FPA or FCA on the bill), and "
    "for which month?",
    "Q4": "If I don't pay on time, what late payment surcharges will be added?",
    "Q5": "Am I consuming more units than in the same month last year?",
    "Q6": "What are my average monthly units consumed, and how does this month compare?",
    "Q7": "How many more units do I consume in summer (June-August) than in winter "
    "(December-February)?",
    "Q8": "Looking at the payments for the 12 months shown on the bill, have I been paying "
    "every bill?",
    "Q9": "Have my units consumed gone up or down over the last 3 months?",
    "Q10": "Based on the 12 months trend, how many units should I expect to consume next month?",
    "Q11": "If I wanted to spread my electricity cost evenly across the year, how much should I "
    "set aside each month?",
    "Q12": "If I consume the same units as last month, what would my bill be roughly?",
}


def _extract(
    extractor: FakeExtractor | None = None, cache: MemoryCache | None = None
) -> ExtractBill:
    extractor = extractor or FakeExtractor({KE_BYTES: kesc_0008(), IESCO_BYTES: iesco_0004()})
    return ExtractBill(FakePreparer(), cache or MemoryCache(), extractor, "fake-v1")


def _reading() -> BillReading:
    return _extract()(KE_BYTES, "KESC_0008")


def _templates(bill_ids: list[str]) -> tuple[list[list[str]], list[list[str]]]:
    level1 = [["bill_id", "json"]] + [[b, ""] for b in bill_ids]
    level2 = [["bill_id", "question_id", "question", "answer"]] + [
        [b, q, QUESTIONS[q], ""] for b in bill_ids for q in QUESTION_IDS
    ]
    return level1, level2


# --- ExtractBill ---------------------------------------------------------------------------


def test_prepare_validates_without_reading_the_bill() -> None:
    """The app shows the cleaned image before (and without) any model call."""
    extractor = FakeExtractor({})
    image = _extract(extractor).prepare(KE_BYTES)
    assert image.sha256 == hashlib.sha256(KE_BYTES).hexdigest()
    assert extractor.calls == 0
    with pytest.raises(ImageRejectedError):
        _extract(extractor).prepare(b"")


def test_second_read_of_same_image_uses_cache() -> None:
    extractor = FakeExtractor({KE_BYTES: kesc_0008()})
    use_case = _extract(extractor)
    first, second = use_case(KE_BYTES, "KESC_0008"), use_case(KE_BYTES, "KESC_0008")
    assert extractor.calls == 1
    assert not first.from_cache
    assert second.from_cache
    assert first.level1_json == second.level1_json


def test_refresh_bypasses_cache() -> None:
    extractor = FakeExtractor({KE_BYTES: kesc_0008()})
    use_case = _extract(extractor)
    use_case(KE_BYTES, "KESC_0008")
    use_case(KE_BYTES, "KESC_0008", refresh=True)
    assert extractor.calls == 2


def test_missing_api_key_without_cache_raises_config_error() -> None:
    use_case = ExtractBill(FakePreparer(), MemoryCache(), None, "fake-v1")
    with pytest.raises(ConfigError):
        use_case(KE_BYTES, "KESC_0008")


def test_missing_api_key_still_serves_cached_evidence() -> None:
    cache = MemoryCache()
    _extract(cache=cache)(KE_BYTES, "KESC_0008")
    offline = ExtractBill(FakePreparer(), cache, None, "fake-v1")
    assert offline(KE_BYTES, "KESC_0008").from_cache


def test_non_bill_image_is_rejected() -> None:
    not_bill = kesc_0008().model_copy(update={"is_electricity_bill": False})
    with pytest.raises(NotABillError):
        _extract(FakeExtractor({KE_BYTES: not_bill}))(KE_BYTES, "KESC_0008")


def test_reading_exposes_level1_and_no_warnings_for_clean_bill() -> None:
    reading = _reading()
    assert reading.level1_json["current_bill"] == 3430.24
    assert reading.warnings == ()


# --- AnswerQuestion ------------------------------------------------------------------------


def test_without_phraser_the_template_answer_is_used() -> None:
    answer = AnswerQuestion(None).standard(_reading().context, "Q5", QUESTIONS["Q5"])
    assert answer.source == "template"
    assert "7.1% higher" in answer.text


def test_grounded_phrasing_is_accepted() -> None:
    phraser = ScriptedPhraser(lambda _q, source: "In short: " + source)
    answer = AnswerQuestion(phraser).standard(_reading().context, "Q5", QUESTIONS["Q5"])
    assert answer.source == "phrased"
    assert answer.text.startswith("In short:")


def test_phrasing_with_an_invented_number_is_rejected_then_falls_back() -> None:
    phraser = ScriptedPhraser(lambda _q, _s: "You used 999 units more than last year.")
    answer = AnswerQuestion(phraser).standard(_reading().context, "Q5", QUESTIONS["Q5"])
    assert answer.source == "template"
    assert phraser.calls == 2  # one regeneration, then the template


def test_estimate_label_must_survive_phrasing() -> None:
    phraser = ScriptedPhraser(lambda _q, s: s.replace("Estimate: ", ""))
    answer = AnswerQuestion(phraser).standard(_reading().context, "Q12", QUESTIONS["Q12"])
    assert answer.source == "template"


def test_phrasing_outage_falls_back_to_template() -> None:
    def outage(_q: str, _s: str) -> str:
        raise ModelUnavailableError("down")

    answer = AnswerQuestion(ScriptedPhraser(outage)).standard(_reading().context, "Q2", "q")
    assert answer.source == "template"


@pytest.mark.parametrize(("qid", "question"), QUESTIONS.items())
def test_router_maps_each_csv_question_to_its_intent(qid: str, question: str) -> None:
    assert route_question(question) == qid


def test_free_form_routes_to_a_calculator() -> None:
    reading = _reading()
    answer = AnswerQuestion(None).free_form(reading.context, reading.level1_json, "What's my FPA?")
    assert answer.question_id == "Q3"


def test_free_form_unknown_question_without_model_is_unsupported() -> None:
    reading = _reading()
    answer = AnswerQuestion(None).free_form(reading.context, reading.level1_json, "Who am I?")
    assert answer.text == UNSUPPORTED_ANSWER


def test_free_form_general_answer_must_be_grounded() -> None:
    reading = _reading()
    good = ScriptedPhraser(lambda _q, _s: "Taxes and duties total PKR 569.62.")
    bad = ScriptedPhraser(lambda _q, _s: "Taxes total PKR 777.77.")
    question = "How much of my bill is taxes?"
    ctx, level1 = reading.context, reading.level1_json
    assert AnswerQuestion(good).free_form(ctx, level1, question).source == "general"
    assert AnswerQuestion(bad).free_form(ctx, level1, question).text == UNSUPPORTED_ANSWER


# --- GenerateSubmission + validator ----------------------------------------------------------


def test_batch_fills_every_cell_and_validates() -> None:
    level1, level2 = _templates(["KESC_0008", "IESCO_0004"])
    images = {"KESC_0008": lambda: KE_BYTES, "IESCO_0004": lambda: IESCO_BYTES}
    result = GenerateSubmission(_extract(), AnswerQuestion(None), max_workers=2)(
        level1, level2, images
    )
    checks = validate_submission(level1, result.level1_rows, level2, result.level2_rows)
    assert all(c.passed for c in checks), checks
    assert json.loads(result.level1_rows[1][1])["provider"] == "KE"
    assert result.failed == []


def test_one_failed_bill_does_not_stop_the_batch() -> None:
    level1, level2 = _templates(["KESC_0008", "LESCO_0001", "IESCO_0002"])
    images = {"KESC_0008": lambda: KE_BYTES, "LESCO_0001": lambda: BROKEN_BYTES}
    result = GenerateSubmission(_extract(), AnswerQuestion(None), max_workers=3)(
        level1, level2, images
    )
    assert sorted(result.failed) == ["IESCO_0002", "LESCO_0001"]
    failed = json.loads(result.level1_rows[2][1])
    assert failed["provider"] == "LESCO"
    assert failed["charges"] == []
    assert failed["current_bill"] is None
    assert result.level2_rows[13][3] == UNREADABLE_ANSWER
    checks = validate_submission(level1, result.level1_rows, level2, result.level2_rows)
    assert all(c.passed for c in checks), checks


def test_unexpected_loader_error_does_not_stop_the_batch() -> None:
    level1, level2 = _templates(["KESC_0008", "IESCO_0004"])

    def exploding() -> bytes:
        raise RuntimeError("disk on fire")

    images = {"KESC_0008": lambda: KE_BYTES, "IESCO_0004": exploding}
    result = GenerateSubmission(_extract(), AnswerQuestion(None), max_workers=2)(
        level1, level2, images
    )
    assert result.failed == ["IESCO_0004"]
    assert json.loads(result.level1_rows[2][1])["current_bill"] is None
    checks = validate_submission(level1, result.level1_rows, level2, result.level2_rows)
    assert all(c.passed for c in checks), checks


def test_unexpected_calculator_error_falls_back_to_unreadable_answer() -> None:
    class ExplodingAnswer:
        def standard(self, *_args: object) -> object:
            raise ZeroDivisionError("calculator bug")

    level1, level2 = _templates(["KESC_0008"])
    result = GenerateSubmission(_extract(), ExplodingAnswer(), max_workers=2)(  # type: ignore[arg-type]  # stub
        level1, level2, {"KESC_0008": lambda: KE_BYTES}
    )
    assert [row[3] for row in result.level2_rows[1:]] == [UNREADABLE_ANSWER] * len(QUESTION_IDS)
    assert result.answer_sources == {"unreadable": len(QUESTION_IDS)}


def test_batch_with_no_key_and_no_cache_raises_config_error() -> None:
    level1, level2 = _templates(["KESC_0008"])
    offline = ExtractBill(FakePreparer(), MemoryCache(), None, "fake-v1")
    with pytest.raises(ConfigError):
        GenerateSubmission(offline, AnswerQuestion(None), 1)(
            level1, level2, {"KESC_0008": lambda: KE_BYTES}
        )


def test_validator_catches_broken_outputs() -> None:
    level1, level2 = _templates(["KESC_0008"])
    bad_json = '{"provider":"XX"}'
    out1 = [level1[0], ["KESC_0008", bad_json]]
    out2 = [level2[0]] + [[*row[:3], ""] for row in level2[1:]]
    out2[1][3] = "Your account 123456789012 is overdue."
    failed = {c.name for c in validate_submission(level1, out1, level2, out2) if not c.passed}
    assert failed == {
        "level2: no empty answer cell",
        "level1: every json matches the 18-key schema",
        "level2: no personal-identifier-like numbers",
    }


def test_validator_catches_reordered_rows_and_bad_types() -> None:
    level1, level2 = _templates(["KESC_0008", "IESCO_0004"])
    reading = _reading().level1_json
    reading["current_bill"] = "3430"
    out1 = [level1[0], ["IESCO_0004", json.dumps(reading)], ["KESC_0008", json.dumps(reading)]]
    failed = {c.name for c in validate_submission(level1, out1, level2, level2) if not c.passed}
    assert "level1: header, row count, order and bill_id" in failed
    assert "level1: every json matches the 18-key schema" in failed
