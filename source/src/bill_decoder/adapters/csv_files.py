"""Read the CSV templates and write the filled CSVs (guide §8.2: UTF-8, CSV library quoting)."""

from __future__ import annotations

import csv
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg", ".webp")
LEVEL1_FILE, LEVEL2_FILE = "level1.csv", "level2.csv"


def read_rows(path: Path) -> list[list[str]]:
    """All rows including the header."""
    with path.open(encoding="utf-8", newline="") as handle:
        return [list(row) for row in csv.reader(handle)]


def write_rows(path: Path, rows: Sequence[Sequence[str]]) -> None:
    """Write UTF-8 (no BOM), CRLF like the templates, minimal quoting, atomically."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    with temp.open("w", encoding="utf-8", newline="") as handle:
        csv.writer(handle, quoting=csv.QUOTE_MINIMAL, lineterminator="\r\n").writerows(rows)
    temp.replace(path)


def bill_images(folder: Path) -> Mapping[str, Callable[[], bytes]]:
    """Map bill_id (file stem) to a loader for each image in ``folder`` (not recursive)."""
    loaders: dict[str, Callable[[], bytes]] = {}
    for path in sorted(folder.iterdir()):
        if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES:
            loaders[path.stem] = path.read_bytes
    return loaders
