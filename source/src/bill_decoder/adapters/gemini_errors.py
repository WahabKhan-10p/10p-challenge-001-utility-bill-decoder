"""Translate Gemini SDK / transport failures into the domain error hierarchy (one place)."""

from __future__ import annotations

import httpx2 as httpx
from google.genai import errors, types

from bill_decoder.domain.errors import BillDecoderError, ConfigError, ModelUnavailableError

SDK_ERRORS = (errors.APIError, httpx.HTTPError)
"""Everything a ``generate_content`` call can raise that is not our own bug."""

_AUTH_STATUS = frozenset({401, 403})
_BLOCKED = frozenset(
    {
        types.FinishReason.SAFETY,
        types.FinishReason.PROHIBITED_CONTENT,
        types.FinishReason.SPII,
        types.FinishReason.RECITATION,
        types.FinishReason.BLOCKLIST,
        types.FinishReason.IMAGE_SAFETY,
        types.FinishReason.IMAGE_PROHIBITED_CONTENT,
    }
)


def translate(error: errors.APIError | httpx.HTTPError) -> BillDecoderError:
    """Map a bad key to ConfigError; rate limits, outages and timeouts to ModelUnavailableError."""
    if isinstance(error, errors.APIError):
        # Gemini answers an invalid key with 400 INVALID_ARGUMENT "API key not valid".
        if error.code in _AUTH_STATUS or "API key" in (error.message or ""):
            return ConfigError(f"API key rejected (status={error.code})")
        return ModelUnavailableError(f"{type(error).__name__} status={error.code}")
    return ModelUnavailableError(type(error).__name__)


def finish_reason(response: types.GenerateContentResponse) -> types.FinishReason | None:
    """The first candidate's finish reason, or None when the prompt itself was blocked."""
    if not response.candidates:
        return None
    return response.candidates[0].finish_reason


def is_blocked(reason: types.FinishReason | None) -> bool:
    """True when the model declined (safety, PII, recitation) or returned no candidate."""
    return reason is None or reason in _BLOCKED
