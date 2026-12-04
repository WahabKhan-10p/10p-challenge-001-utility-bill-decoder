"""Redacted JSONL log of every model interaction (guide §8.4 LLM trajectory)."""

from __future__ import annotations

import json
import re
import threading
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path

_SECRET = re.compile(r"sk-ant-[A-Za-z0-9_\-]+|AIza[A-Za-z0-9_\-]{20,}")  # Anthropic | Google
_LONG_DIGITS = re.compile(r"\d{9,}")


def redact(text: str) -> str:
    """Remove API-key-like and identifier-like strings."""
    return _LONG_DIGITS.sub("[number]", _SECRET.sub("[secret]", text))


class JsonlTrajectoryLog:
    """Appends one JSON line per event to <dir>/<run_id>.jsonl. Thread-safe."""

    def __init__(self, directory: Path, run_id: str | None = None) -> None:
        stamp = run_id or datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        self.path = directory / f"{stamp}.jsonl"
        self._lock = threading.Lock()

    def record(self, event: Mapping[str, object]) -> None:
        """Write one redacted event with a UTC timestamp."""
        payload = {"ts": datetime.now(UTC).isoformat(timespec="seconds"), **event}
        line = redact(json.dumps(payload, ensure_ascii=False, default=str))
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(line + "\n")
