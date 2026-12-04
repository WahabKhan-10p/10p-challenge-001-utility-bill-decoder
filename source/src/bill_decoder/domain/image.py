"""A bill image that has passed upload checks and been re-encoded."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

MediaType = Literal["image/png", "image/jpeg", "image/webp"]


@dataclass(frozen=True, slots=True)
class PreparedImage:
    """Re-encoded image bytes, their media type and the SHA-256 of those bytes."""

    data: bytes
    media_type: MediaType
    sha256: str
    width: int
    height: int
