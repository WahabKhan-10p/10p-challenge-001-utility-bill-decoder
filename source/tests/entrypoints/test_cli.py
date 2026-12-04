"""CLI behaviour end to end with real adapters, no API key, and a pre-filled cache."""

from __future__ import annotations

import io
import shutil
from pathlib import Path

import pytest
from PIL import Image

from bill_decoder.adapters.csv_files import read_rows, write_rows
from bill_decoder.adapters.evidence_cache import JsonFileEvidenceCache
from bill_decoder.adapters.image_prep import PillowImagePreparer
from bill_decoder.adapters.settings import REPO_ROOT, Settings
from bill_decoder.entrypoints import cli
from tests.fixtures import kesc_0008

TEMPLATES = REPO_ROOT / "Challenge - 001" / "test" / "csv"


@pytest.fixture
def env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Isolated settings: temp cache, trajectory and output; no API key."""
    for name, value in {
        "GEMINI_API_KEY": "",
        "CACHE_DIR": str(tmp_path / "cache"),
        "TRAJECTORY_DIR": str(tmp_path / "traj"),
        "OUTPUT_DIR": str(tmp_path / "out"),
    }.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setattr(Settings, "model_config", {**Settings.model_config, "env_file": None})
    return tmp_path


def _bill_png() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (1300, 1800), "white").save(buffer, format="PNG")
    return buffer.getvalue()


@pytest.mark.usefixtures("env")
def test_generate_without_key_or_cache_exits_with_config_message(
    capsys: pytest.CaptureFixture[str],
) -> None:
    bills = REPO_ROOT / "Challenge - 001" / "test" / "bills"
    code = cli.main(["generate", "--templates", str(TEMPLATES), "--bills", str(bills)])
    assert code == cli.EXIT_CONFIG
    output = capsys.readouterr().out
    assert "GEMINI_API_KEY" in output
    assert "Traceback" not in output


def test_generate_uses_cache_offline_and_writes_valid_csvs(
    env: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    bills, templates = env / "bills", env / "templates"
    bills.mkdir()
    templates.mkdir()
    raw = _bill_png()
    (bills / "KESC_0008.png").write_bytes(raw)
    level1 = [*read_rows(TEMPLATES / "level1.csv")[:1], ["KESC_0008", ""], ["LESCO_0009", ""]]
    level2 = read_rows(TEMPLATES / "level2.csv")[:1]
    level2 += [["KESC_0008", r[1], r[2], ""] for r in read_rows(TEMPLATES / "level2.csv")[1:13]]
    write_rows(templates / "level1.csv", level1)
    write_rows(templates / "level2.csv", level2)
    sha = PillowImagePreparer().prepare(raw).sha256
    JsonFileEvidenceCache(env / "cache").put(
        f"{sha}__{Settings().extraction_namespace}", kesc_0008()
    )

    code = cli.main(["generate", "--templates", str(templates), "--bills", str(bills)])

    output = capsys.readouterr().out
    assert code == cli.EXIT_PARTIAL  # LESCO_0009 has no image
    assert "KESC_0008: ok (cache)" in output
    assert "LESCO_0009: FAILED" in output
    assert "[FAIL]" not in output
    assert cli.main(["validate", "--templates", str(templates)]) == cli.EXIT_OK
    written = read_rows(env / "out" / "level1.csv")
    assert '"current_bill":3430.24' in written[1][1]


def test_validate_reports_invalid_outputs(env: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out = env / "out"
    out.mkdir()
    shutil.copy(TEMPLATES / "level1.csv", out / "level1.csv")  # empty json cells
    shutil.copy(TEMPLATES / "level2.csv", out / "level2.csv")
    assert cli.main(["validate", "--templates", str(TEMPLATES)]) == cli.EXIT_INVALID
    assert "[FAIL] level1: no empty json cell" in capsys.readouterr().out


def test_missing_templates_give_a_friendly_message(
    env: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert cli.main(["validate", "--templates", str(env / "nope")]) == cli.EXIT_CONFIG
    assert "Could not read or write a file" in capsys.readouterr().out
