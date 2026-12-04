"""VisionExtractor adapter: Gemini reads the bill image into BillEvidence (JSON-schema output)."""

from __future__ import annotations

import time

from google import genai
from google.genai import types
from pydantic import ValidationError

from bill_decoder.adapters.gemini_errors import SDK_ERRORS, finish_reason, is_blocked, translate
from bill_decoder.domain.errors import ExtractionSchemaError, ModelUnavailableError
from bill_decoder.domain.evidence import BillEvidence
from bill_decoder.domain.image import PreparedImage
from bill_decoder.ports import TrajectoryLog

EXTRACTION_MAX_TOKENS = 32000
_ATTEMPTS = 2  # one retry on schema-invalid or truncated output (FR-ERR-03)
_THINKING = types.ThinkingLevel.HIGH
_RESOLUTION = types.MediaResolution.MEDIA_RESOLUTION_HIGH  # small print on bills


class GeminiVisionExtractor:
    """Calls the extraction model with the versioned prompt and the BillEvidence JSON schema."""

    def __init__(
        self,
        client: genai.Client,
        model: str,
        prompt: str,
        prompt_version: str,
        trajectory: TrajectoryLog,
    ) -> None:
        self._client = client
        self._model = model
        self._prompt_version = prompt_version
        self._trajectory = trajectory
        self._config = types.GenerateContentConfig(
            system_instruction=prompt,
            response_mime_type="application/json",
            response_json_schema=BillEvidence.model_json_schema(),
            thinking_config=types.ThinkingConfig(thinking_level=_THINKING),
            media_resolution=_RESOLUTION,
            max_output_tokens=EXTRACTION_MAX_TOKENS,
        )

    @property
    def cache_namespace(self) -> str:
        """Prompt version + model."""
        return f"{self._prompt_version}__{self._model}"

    def extract(self, image: PreparedImage, provider_hint: str | None) -> BillEvidence:
        """Transcribe ``image``; retries once if the output doesn't fit the schema."""
        for attempt in range(1, _ATTEMPTS + 1):
            evidence = self._attempt(image, provider_hint, attempt)
            if evidence is not None:
                return evidence
        raise ExtractionSchemaError(f"no schema-valid evidence after {_ATTEMPTS} attempts")

    def _attempt(
        self, image: PreparedImage, provider_hint: str | None, attempt: int
    ) -> BillEvidence | None:
        started = time.monotonic()
        try:
            response = self._call(image, provider_hint)
        except SDK_ERRORS as error:
            self._log(image, attempt, started, f"error:{type(error).__name__}")
            raise translate(error) from error
        reason = finish_reason(response)
        if is_blocked(reason):
            details = _details(response, None)
            self._log(image, attempt, started, f"blocked:{reason}", details)
            raise ModelUnavailableError(f"extraction model declined the request ({reason})")
        evidence = _parse(response.text)
        outcome = str(reason) if evidence is not None else "schema_invalid"
        self._log(image, attempt, started, outcome, _details(response, evidence))
        return evidence

    def _call(
        self, image: PreparedImage, provider_hint: str | None
    ) -> types.GenerateContentResponse:
        hint = f"File name suggests provider: {provider_hint}." if provider_hint else ""
        parts = [
            types.Part.from_bytes(data=image.data, mime_type=image.media_type),
            types.Part.from_text(text=f"Transcribe this bill into the evidence record. {hint}"),
        ]
        contents = [types.Content(role="user", parts=parts)]
        return self._client.models.generate_content(
            model=self._model, contents=contents, config=self._config
        )

    def _log(
        self,
        image: PreparedImage,
        attempt: int,
        started: float,
        outcome: str,
        details: dict[str, object] | None = None,
    ) -> None:
        event: dict[str, object] = {
            "kind": "extraction",
            "model": self._model,
            "prompt_version": self._prompt_version,
            "image_sha256": image.sha256,
            "image_size": f"{image.width}x{image.height}",
            "attempt": attempt,
            "outcome": outcome,
            "latency_s": round(time.monotonic() - started, 2),
            "params": {
                "max_output_tokens": EXTRACTION_MAX_TOKENS,
                "thinking_level": _THINKING.value,
                "media_resolution": _RESOLUTION.value,
            },
        }
        self._trajectory.record({**event, **(details or {})})


def _details(
    response: types.GenerateContentResponse, evidence: BillEvidence | None
) -> dict[str, object]:
    """Trajectory fields from a response: served model, token usage, parsed output (no image)."""
    usage = response.usage_metadata
    return {
        "served_by": response.model_version,
        "usage": usage.model_dump(mode="json", exclude_none=True) if usage else None,
        "output": evidence.model_dump(mode="json") if evidence is not None else None,
    }


def _parse(text: str | None) -> BillEvidence | None:
    """Schema-validate the model's JSON; None (→ retry) when it is missing or doesn't fit."""
    if not text:
        return None
    try:
        return BillEvidence.model_validate_json(text)
    except ValidationError:
        return None
