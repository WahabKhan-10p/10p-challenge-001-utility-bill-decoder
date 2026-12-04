"""In-memory fakes for the ports (unit tests never touch the network)."""

from __future__ import annotations

import hashlib
from collections.abc import Callable, Mapping

from bill_decoder.domain.errors import ImageRejectedError, ModelUnavailableError
from bill_decoder.domain.evidence import BillEvidence
from bill_decoder.domain.image import PreparedImage


class FakePreparer:
    """Accepts any bytes except b'' and hashes them."""

    def prepare(self, raw: bytes) -> PreparedImage:
        if not raw:
            raise ImageRejectedError("empty")
        sha = hashlib.sha256(raw).hexdigest()
        return PreparedImage(data=raw, media_type="image/png", sha256=sha, width=10, height=10)


class FakeExtractor:
    """Returns evidence by image bytes; raises ModelUnavailableError for unknown images."""

    cache_namespace = "fake-v1"

    def __init__(self, by_bytes: Mapping[bytes, BillEvidence]) -> None:
        self._by_bytes = by_bytes
        self.calls = 0

    def extract(self, image: PreparedImage, provider_hint: str | None) -> BillEvidence:
        self.calls += 1
        self.last_hint = provider_hint
        if image.data not in self._by_bytes:
            raise ModelUnavailableError("simulated outage")
        return self._by_bytes[image.data]


class MemoryCache:
    """Dict-backed evidence cache."""

    def __init__(self) -> None:
        self.items: dict[str, BillEvidence] = {}

    def get(self, key: str) -> BillEvidence | None:
        return self.items.get(key)

    def put(self, key: str, evidence: BillEvidence) -> None:
        self.items[key] = evidence


class ScriptedPhraser:
    """Returns phrasings from a function of (question, source)."""

    def __init__(self, script: Callable[[str, str], str]) -> None:
        self._script = script
        self.calls = 0

    def phrase(self, question: str, facts_answer: str) -> str:
        self.calls += 1
        return self._script(question, facts_answer)
