"""Load versioned prompt files from source/prompts (what's in the repo is what runs)."""

from __future__ import annotations

import re
from pathlib import Path

from bill_decoder.domain.errors import ConfigError

_VERSION = re.compile(r"^[a-z0-9_]+$")


def load_prompt(prompts_dir: Path, version: str) -> str:
    """Return the text of ``<prompts_dir>/<version>.md``."""
    if not _VERSION.match(version):
        raise ConfigError(f"invalid prompt version {version!r}")
    path = prompts_dir / f"{version}.md"
    if not path.is_file():
        raise ConfigError(f"prompt file {path.name} not found")
    return path.read_text(encoding="utf-8")
