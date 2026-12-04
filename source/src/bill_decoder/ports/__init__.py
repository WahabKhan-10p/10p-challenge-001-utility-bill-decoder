"""Ports: the interfaces the application needs from the outside world."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Protocol

from bill_decoder.domain.evidence import BillEvidence
from bill_decoder.domain.image import PreparedImage


class ImagePreparer(Protocol):
    """Validates and re-encodes raw upload bytes."""

    def prepare(self, raw: bytes) -> PreparedImage:
        """Return a safe, re-encoded image or raise ImageRejectedError."""
        ...


class VisionExtractor(Protocol):
    """Transcribes a bill image into BillEvidence."""

    @property
    def cache_namespace(self) -> str:
        """Identifies prompt version + model, so cached evidence is keyed correctly."""
        ...

    def extract(self, image: PreparedImage, provider_hint: str | None) -> BillEvidence:
        """Transcribe the image. Raises ModelUnavailableError or ExtractionSchemaError."""
        ...


class EvidenceCache(Protocol):
    """Stores evidence by image hash and namespace."""

    def get(self, key: str) -> BillEvidence | None:
        """Cached evidence for ``key``, if any."""
        ...

    def put(self, key: str, evidence: BillEvidence) -> None:
        """Store evidence under ``key``."""
        ...


class AnswerPhraser(Protocol):
    """Rewrites a computed answer in friendlier words without adding facts."""

    def phrase(self, question: str, facts_answer: str) -> str:
        """Return the reworded answer. Raises ModelUnavailableError on failure."""
        ...


class TrajectoryLog(Protocol):
    """Append-only, redacted log of model interactions."""

    def record(self, event: Mapping[str, object]) -> None:
        """Write one event."""
        ...
