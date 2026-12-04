"""Composition root: wires adapters into use cases. Shared by the CLI and the web app."""

from __future__ import annotations

from dataclasses import dataclass

from google import genai
from google.genai import types

from bill_decoder.adapters.evidence_cache import JsonFileEvidenceCache
from bill_decoder.adapters.gemini_phraser import GeminiAnswerPhraser
from bill_decoder.adapters.gemini_vision import GeminiVisionExtractor
from bill_decoder.adapters.image_prep import PillowImagePreparer
from bill_decoder.adapters.prompts import load_prompt
from bill_decoder.adapters.settings import Settings
from bill_decoder.adapters.trajectory_log import JsonlTrajectoryLog
from bill_decoder.application.answer_question import AnswerQuestion
from bill_decoder.application.extract_bill import ExtractBill
from bill_decoder.application.generate_submission import GenerateSubmission


@dataclass(frozen=True)
class App:
    """The wired use cases."""

    settings: Settings
    extract: ExtractBill
    answer: AnswerQuestion
    generate: GenerateSubmission
    trajectory: JsonlTrajectoryLog
    online: bool


def build_app(settings: Settings, *, phrasing: bool = True) -> App:
    """Wire everything. Without an API key the app still serves cached bills, template answers."""
    trajectory = JsonlTrajectoryLog(settings.trajectory_dir)
    extractor: GeminiVisionExtractor | None = None
    phraser: GeminiAnswerPhraser | None = None
    if settings.has_api_key and settings.gemini_api_key is not None:
        api_key = settings.gemini_api_key.get_secret_value()
        extractor = GeminiVisionExtractor(
            _client(api_key, settings.extraction_timeout_seconds),
            settings.extraction_model,
            load_prompt(settings.prompts_dir, settings.extraction_prompt_version),
            settings.extraction_prompt_version,
            trajectory,
        )
        if phrasing:
            phraser = GeminiAnswerPhraser(
                _client(api_key, settings.phrasing_timeout_seconds),
                settings.phrasing_model,
                load_prompt(settings.prompts_dir, settings.phrasing_prompt_version),
                settings.phrasing_prompt_version,
                trajectory,
            )
    extract = ExtractBill(
        PillowImagePreparer(),
        JsonFileEvidenceCache(settings.cache_dir),
        extractor,
        settings.extraction_namespace,
    )
    answer = AnswerQuestion(phraser)
    generate = GenerateSubmission(extract, answer, settings.max_concurrency)
    return App(settings, extract, answer, generate, trajectory, online=extractor is not None)


def _client(api_key: str, timeout_seconds: float) -> genai.Client:
    """Gemini client with a timeout and backoff on rate limits (free tier) and outages."""
    retry = types.HttpRetryOptions(
        attempts=5, initial_delay=4.0, max_delay=60.0, http_status_codes=[429, 500, 503, 504]
    )
    options = types.HttpOptions(timeout=int(timeout_seconds * 1000), retry_options=retry)
    return genai.Client(api_key=api_key, http_options=options)
