"""Composition root: online wiring with a key, offline without one (no network calls)."""

from __future__ import annotations

from pathlib import Path

from bill_decoder.adapters.gemini_phraser import GeminiAnswerPhraser
from bill_decoder.adapters.gemini_vision import GeminiVisionExtractor
from bill_decoder.adapters.settings import Settings
from bill_decoder.entrypoints.compose import build_app


def _settings(tmp_path: Path, key: str | None) -> Settings:
    return Settings(
        _env_file=None,
        gemini_api_key=key,
        cache_dir=tmp_path / "cache",
        trajectory_dir=tmp_path / "traj",
    )


def test_with_a_key_the_app_is_online_with_gemini_adapters(tmp_path: Path) -> None:
    app = build_app(_settings(tmp_path, "AIza-test-key"))
    assert app.online
    assert isinstance(app.extract._extractor, GeminiVisionExtractor)
    assert isinstance(app.answer._phraser, GeminiAnswerPhraser)


def test_phrasing_can_be_switched_off(tmp_path: Path) -> None:
    app = build_app(_settings(tmp_path, "AIza-test-key"), phrasing=False)
    assert app.online
    assert app.answer._phraser is None


def test_without_a_key_the_app_is_offline(tmp_path: Path) -> None:
    app = build_app(_settings(tmp_path, None))
    assert not app.online
    assert app.answer._phraser is None
