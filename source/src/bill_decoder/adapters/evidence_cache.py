"""File-backed evidence cache keyed by prepared-image SHA-256 + namespace (ADR 0005)."""

from __future__ import annotations

import logging
import re
from pathlib import Path

from pydantic import ValidationError

from bill_decoder.domain.evidence import BillEvidence

_SAFE_KEY = re.compile(r"^[A-Za-z0-9_.\-]{1,200}$")
_log = logging.getLogger(__name__)


class JsonFileEvidenceCache:
    """One JSON file per key. Never stores image bytes."""

    def __init__(self, directory: Path) -> None:
        self._dir = directory

    def _path(self, key: str) -> Path:
        if not _SAFE_KEY.match(key):
            raise ValueError("unsafe cache key")
        return self._dir / f"{key}.json"

    def get(self, key: str) -> BillEvidence | None:
        """Cached evidence, or None if absent or unreadable (treated as a miss)."""
        path = self._path(key)
        if not path.is_file():
            return None
        try:
            return BillEvidence.model_validate_json(path.read_text(encoding="utf-8"))
        except (ValidationError, OSError) as error:
            _log.warning("ignoring unreadable cache entry %s: %s", path.name, type(error).__name__)
            return None

    def put(self, key: str, evidence: BillEvidence) -> None:
        """Write atomically (temp file + replace)."""
        self._dir.mkdir(parents=True, exist_ok=True)
        path = self._path(key)
        temp = path.with_suffix(".tmp")
        temp.write_text(evidence.model_dump_json(indent=2), encoding="utf-8")
        temp.replace(path)
