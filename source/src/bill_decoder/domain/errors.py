"""Typed errors. Adapters translate SDK/IO failures into these; entrypoints map them to
user-facing messages in one place."""

from __future__ import annotations


class BillDecoderError(Exception):
    """Base class. ``user_message`` is safe to show; ``str(error)`` is for logs."""

    user_message = "Something went wrong while reading the bill."


class ConfigError(BillDecoderError):
    """Missing or invalid configuration, e.g. no API key."""

    user_message = (
        "API key missing or invalid: set GEMINI_API_KEY in source/.env (see .env.example)."
    )


class ImageRejectedError(BillDecoderError):
    """The upload is not a supported, decodable image within the limits."""

    user_message = "This file isn't a supported image. Upload a PNG, JPG or WEBP up to 10 MB."


class NotABillError(BillDecoderError):
    """The image is readable but is not a KE, LESCO or IESCO electricity bill."""

    user_message = "This doesn't look like a K-Electric, LESCO or IESCO electricity bill."


class ModelUnavailableError(BillDecoderError):
    """The model API timed out, was rate limited, refused or returned a server error."""

    user_message = "The reading service is unavailable right now. Please try again in a minute."


class ExtractionSchemaError(BillDecoderError):
    """The model's output did not match the evidence schema after a retry."""

    user_message = "We couldn't read this bill reliably. Try a clearer, straighter photo."
