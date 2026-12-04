import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from bill_decoder.adapters.csv_files import bill_images, read_rows, write_rows
from bill_decoder.adapters.evidence_cache import JsonFileEvidenceCache
from bill_decoder.adapters.prompts import load_prompt
from bill_decoder.adapters.settings import ALLOWED_MODELS, SOURCE_DIR, Settings
from bill_decoder.adapters.trajectory_log import JsonlTrajectoryLog, redact
from bill_decoder.domain.errors import ConfigError
from tests.fixtures import kesc_0008


def test_cache_round_trips_evidence(tmp_path: Path) -> None:
    cache = JsonFileEvidenceCache(tmp_path)
    cache.put("abc__v1", kesc_0008())
    assert cache.get("abc__v1") == kesc_0008()
    assert cache.get("missing") is None


def test_cache_treats_corrupt_entries_as_misses(tmp_path: Path) -> None:
    (tmp_path / "bad.json").write_text("{not json", encoding="utf-8")
    assert JsonFileEvidenceCache(tmp_path).get("bad") is None


@pytest.mark.parametrize("key", ["../escape", "a/b", "", "c:\\x"])
def test_cache_rejects_path_like_keys(tmp_path: Path, key: str) -> None:
    with pytest.raises(ValueError, match="unsafe"):
        JsonFileEvidenceCache(tmp_path).get(key)


def test_csv_round_trip_quotes_json_like_the_guide(tmp_path: Path) -> None:
    rows = [["bill_id", "json"], ["KESC_0008", json.dumps({"provider": "KE", "x": "a,b"})]]
    path = tmp_path / "level1.csv"
    write_rows(path, rows)
    raw = path.read_bytes()
    assert b'KESC_0008,"{""provider"": ""KE""' in raw
    assert raw.endswith(b"\r\n")
    assert not raw.startswith(b"\xef\xbb\xbf")  # UTF-8 without BOM, like the templates
    assert read_rows(path) == rows


def test_bill_images_maps_stems_to_loaders(tmp_path: Path) -> None:
    (tmp_path / "KESC_0002.png").write_bytes(b"png")
    (tmp_path / "IESCO_0002.jpg").write_bytes(b"jpg")
    (tmp_path / "notes.txt").write_text("x", encoding="utf-8")
    images = bill_images(tmp_path)
    assert sorted(images) == ["IESCO_0002", "KESC_0002"]
    assert images["KESC_0002"]() == b"png"


def test_trajectory_redacts_keys_and_identifier_numbers(tmp_path: Path) -> None:
    log = JsonlTrajectoryLog(tmp_path, run_id="run")
    log.record({"note": "key sk-ant-abc123 account 1234567890123", "units": 151})
    line = json.loads(log.path.read_text(encoding="utf-8"))
    assert "sk-ant" not in line["note"]
    assert "1234567890123" not in line["note"]
    assert line["units"] == 151
    assert redact("Rs. 3,430.24") == "Rs. 3,430.24"


def test_prompt_loader_reads_versioned_files_only(tmp_path: Path) -> None:
    (tmp_path / "extract_v1.md").write_text("hello", encoding="utf-8")
    assert load_prompt(tmp_path, "extract_v1") == "hello"
    with pytest.raises(ConfigError):
        load_prompt(tmp_path, "../secrets")
    with pytest.raises(ConfigError):
        load_prompt(tmp_path, "missing_v9")


def test_repo_prompts_exist() -> None:
    settings = Settings(_env_file=None)
    assert load_prompt(settings.prompts_dir, settings.extraction_prompt_version)
    assert load_prompt(settings.prompts_dir, settings.phrasing_prompt_version)


def test_settings_treat_placeholder_key_as_missing() -> None:
    assert not Settings(_env_file=None, gemini_api_key="your-api-key-here").has_api_key
    assert Settings(_env_file=None, gemini_api_key="AIza-real").has_api_key
    assert Settings(_env_file=None).extraction_namespace == "extract_v3__gemini-3.5-flash"
    assert SOURCE_DIR.name == "source"


@pytest.mark.parametrize("model", ["claude-opus-5-5", "gpt-4o", "gemini-3.6-flash", ""])
def test_settings_refuse_models_off_the_challenge_allow_list(model: str) -> None:
    with pytest.raises(ValidationError, match="allow-list"):
        Settings(_env_file=None, extraction_model=model)
    with pytest.raises(ValidationError, match="allow-list"):
        Settings(_env_file=None, phrasing_model=model)


def test_default_models_are_allowed() -> None:
    settings = Settings(_env_file=None)
    assert {settings.extraction_model, settings.phrasing_model} <= ALLOWED_MODELS


# Built at runtime so no real-looking key literal sits in the source (the packager scans for them).
@pytest.mark.parametrize("key", ["AIza" + "Fake0" * 7, "sk-ant-" + "api03-abcDEF_123-xyz"])
def test_redact_masks_gemini_and_anthropic_style_keys(key: str) -> None:
    assert redact(f"key={key} end") == "key=[secret] end"
