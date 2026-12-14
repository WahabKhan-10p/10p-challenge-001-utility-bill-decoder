"""Gemini adapters against a stub client (no network)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx2 as httpx
import pytest
from google.genai import errors, types

from bill_decoder.adapters.gemini_phraser import GeminiAnswerPhraser
from bill_decoder.adapters.gemini_vision import GeminiVisionExtractor
from bill_decoder.adapters.settings import Settings
from bill_decoder.adapters.trajectory_log import JsonlTrajectoryLog
from bill_decoder.domain.errors import ConfigError, ExtractionSchemaError, ModelUnavailableError
from bill_decoder.domain.evidence import BillEvidence
from bill_decoder.domain.image import PreparedImage
from tests.fixtures import kesc_0008

IMAGE = PreparedImage(b"png", "image/png", "a" * 64, 10, 10)
_USAGE = types.GenerateContentResponseUsageMetadata(prompt_token_count=10, candidates_token_count=5)


def _response(text: str | None, finish: str = "STOP") -> SimpleNamespace:
    candidate = SimpleNamespace(finish_reason=types.FinishReason(finish))
    return SimpleNamespace(
        text=text, candidates=[candidate], model_version="served-model", usage_metadata=_USAGE
    )


def _no_candidates() -> SimpleNamespace:
    return SimpleNamespace(
        text=None, candidates=None, model_version="served-model", usage_metadata=None
    )


class StubClient:
    """Mimics client.models.generate_content with scripted results."""

    def __init__(self, results: list[Any]) -> None:
        self._results = results
        self.kwargs: list[dict[str, Any]] = []
        self.models = SimpleNamespace(generate_content=self._next)

    def _next(self, **kwargs: Any) -> Any:
        self.kwargs.append(kwargs)
        result = self._results.pop(0)
        if isinstance(result, BaseException):
            raise result
        return result


def _extractor(client: StubClient, tmp_path: Path) -> GeminiVisionExtractor:
    log = JsonlTrajectoryLog(tmp_path, run_id="t")
    return GeminiVisionExtractor(client, "gemini-3.5-flash", "prompt", "extract_v1", log)  # type: ignore[arg-type]  # stub client


def _phraser(client: StubClient, tmp_path: Path) -> GeminiAnswerPhraser:
    log = JsonlTrajectoryLog(tmp_path, run_id="t")
    return GeminiAnswerPhraser(client, "gemini-3.5-flash-lite", "prompt", "phrase_v1", log)  # type: ignore[arg-type]  # stub client


def _good() -> str:
    return kesc_0008().model_dump_json()


def _api_error(code: int, message: str = "boom") -> errors.APIError:
    cls = errors.ClientError if code < 500 else errors.ServerError
    return cls(code, {"error": {"code": code, "message": message, "status": "X"}})


def test_extractor_sends_image_schema_and_thinking(tmp_path: Path) -> None:
    client = StubClient([_response(_good())])
    evidence = _extractor(client, tmp_path).extract(IMAGE, "KE")
    assert evidence == kesc_0008()
    sent = client.kwargs[0]
    assert sent["model"] == "gemini-3.5-flash"
    config: types.GenerateContentConfig = sent["config"]
    assert config.response_mime_type == "application/json"
    assert config.response_json_schema == BillEvidence.model_json_schema()
    assert config.system_instruction == "prompt"
    assert config.thinking_config is not None
    assert config.thinking_config.thinking_level == types.ThinkingLevel.HIGH
    assert config.media_resolution == types.MediaResolution.MEDIA_RESOLUTION_HIGH
    assert config.temperature is None  # Gemini 3.x: keep sampling defaults
    (content,) = sent["contents"]
    assert content.parts is not None
    image_part, text_part = content.parts
    assert image_part.inline_data.mime_type == "image/png"
    assert image_part.inline_data.data == b"png"
    assert "KE" in text_part.text


def test_extractor_logs_hash_not_image_bytes(tmp_path: Path) -> None:
    _extractor(StubClient([_response(_good())]), tmp_path).extract(IMAGE, None)
    (log_file,) = tmp_path.glob("*.jsonl")
    event = json.loads(log_file.read_text(encoding="utf-8").splitlines()[0])
    assert event["image_sha256"] == "a" * 64
    assert event["served_by"] == "served-model"
    assert event["usage"]["prompt_token_count"] == 10
    assert "cG5n" not in log_file.read_text(encoding="utf-8")  # base64 of the image bytes


def test_settings_namespace_names_prompt_and_model() -> None:
    settings = Settings(extraction_prompt_version="extract_v1", extraction_model="gemini-3.5-flash")
    assert settings.extraction_namespace == "extract_v1__gemini-3.5-flash"


@pytest.mark.parametrize("bad", ['{"not": "evidence"}', "not json", None])
def test_extractor_retries_once_on_schema_invalid_output(tmp_path: Path, bad: str | None) -> None:
    client = StubClient([_response(bad), _response(_good())])
    assert _extractor(client, tmp_path).extract(IMAGE, None) == kesc_0008()
    assert len(client.kwargs) == 2


def test_extractor_truncated_output_is_retried(tmp_path: Path) -> None:
    client = StubClient([_response(_good()[:50], "MAX_TOKENS"), _response(_good())])
    assert _extractor(client, tmp_path).extract(IMAGE, None) == kesc_0008()


def test_extractor_gives_up_after_two_bad_outputs(tmp_path: Path) -> None:
    client = StubClient([_response("{}"), _response("{}")])
    with pytest.raises(ExtractionSchemaError):
        _extractor(client, tmp_path).extract(IMAGE, None)


@pytest.mark.parametrize("finish", ["SAFETY", "PROHIBITED_CONTENT", "SPII", "RECITATION"])
def test_extractor_blocked_output_is_model_unavailable(tmp_path: Path, finish: str) -> None:
    with pytest.raises(ModelUnavailableError):
        _extractor(StubClient([_response(None, finish)]), tmp_path).extract(IMAGE, None)


def test_extractor_blocked_prompt_is_model_unavailable(tmp_path: Path) -> None:
    with pytest.raises(ModelUnavailableError):
        _extractor(StubClient([_no_candidates()]), tmp_path).extract(IMAGE, None)


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (_api_error(401), ConfigError),
        (_api_error(403), ConfigError),
        (_api_error(400, "API key not valid. Please pass a valid API key."), ConfigError),
        (_api_error(400, "Request contains an invalid argument."), ModelUnavailableError),
        (_api_error(429), ModelUnavailableError),
        (_api_error(503), ModelUnavailableError),
        (httpx.ReadTimeout("slow"), ModelUnavailableError),
    ],
)
def test_sdk_errors_are_translated(
    tmp_path: Path, error: Exception, expected: type[Exception]
) -> None:
    with pytest.raises(expected):
        _extractor(StubClient([error]), tmp_path).extract(IMAGE, None)
    with pytest.raises(expected):
        _phraser(StubClient([error]), tmp_path).phrase("q", "facts")


def test_phraser_returns_stripped_text(tmp_path: Path) -> None:
    client = StubClient([_response("  Your bill is PKR 3,430.  ")])
    assert _phraser(client, tmp_path).phrase("How much?", "PKR 3,430") == "Your bill is PKR 3,430."
    sent = client.kwargs[0]
    assert sent["model"] == "gemini-3.5-flash-lite"
    assert "How much?" in sent["contents"]
    assert "PKR 3,430" in sent["contents"]
    assert sent["config"].system_instruction == "prompt"


def test_phraser_trajectory_never_stores_the_question_text(tmp_path: Path) -> None:
    question = "Why is my bill so high, account 1234?"
    _phraser(StubClient([_response("ok")]), tmp_path).phrase(question, "PKR 3,430")
    text = next(tmp_path.rglob("*.jsonl")).read_text(encoding="utf-8")
    event = json.loads(text.splitlines()[-1])
    assert "question" not in event
    assert question not in text
    assert event["question_sha256"] == hashlib.sha256(question.encode()).hexdigest()
    assert event["question_len"] == len(question)
    assert event["facts"] == "PKR 3,430"


@pytest.mark.parametrize(
    "response", [_response("cut off", "MAX_TOKENS"), _response(""), _no_candidates()]
)
def test_phraser_incomplete_output_is_an_error(tmp_path: Path, response: Any) -> None:
    with pytest.raises(ModelUnavailableError):
        _phraser(StubClient([response]), tmp_path).phrase("q", "facts")
