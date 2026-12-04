"""Typed settings, loaded once from the environment / source/.env (the only env reads)."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

from pydantic import AfterValidator, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

SOURCE_DIR = Path(__file__).resolve().parents[3]
REPO_ROOT = SOURCE_DIR.parent

ALLOWED_MODELS = frozenset(
    {"gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash", "gemini-3.1-flash-lite"}
)
"""Challenge 001 allow-list (Gemini entries; the only provider wired). Any other model zeroes
the AI-engineering score, so settings refuse it at start-up."""


def _allowed(model: str) -> str:
    if model not in ALLOWED_MODELS:
        allowed = ", ".join(sorted(ALLOWED_MODELS))
        raise ValueError(f"model {model!r} is not on the challenge allow-list ({allowed})")
    return model


AllowedModel = Annotated[str, AfterValidator(_allowed)]


class Settings(BaseSettings):
    """Every environment variable the code reads (mirrored in .env.example)."""

    model_config = SettingsConfigDict(
        env_file=SOURCE_DIR / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    gemini_api_key: SecretStr | None = Field(default=None)
    extraction_model: AllowedModel = "gemini-3.5-flash"
    phrasing_model: AllowedModel = "gemini-3.5-flash-lite"
    extraction_prompt_version: str = "extract_v3"
    phrasing_prompt_version: str = "phrase_v1"
    max_concurrency: int = Field(default=2, ge=1, le=8)  # free-tier RPM
    extraction_timeout_seconds: float = Field(default=180.0, gt=0)
    phrasing_timeout_seconds: float = Field(default=30.0, gt=0)
    cache_dir: Path = SOURCE_DIR / "cache" / "evidence"
    trajectory_dir: Path = SOURCE_DIR / "trajectory" / "runs"
    prompts_dir: Path = SOURCE_DIR / "prompts"
    bills_dir: Path = REPO_ROOT / "Challenge - 001" / "test" / "bills"
    train_bills_dir: Path = REPO_ROOT / "Challenge - 001" / "train" / "bills"
    templates_dir: Path = REPO_ROOT / "Challenge - 001" / "test" / "csv"
    output_dir: Path = REPO_ROOT / "output"

    @property
    def has_api_key(self) -> bool:
        """True when a non-placeholder API key is configured."""
        key = self.gemini_api_key.get_secret_value() if self.gemini_api_key else ""
        return bool(key) and not key.startswith("your-")

    @property
    def extraction_namespace(self) -> str:
        """Cache namespace: prompt version + model (ADR 0005)."""
        return f"{self.extraction_prompt_version}__{self.extraction_model}"
