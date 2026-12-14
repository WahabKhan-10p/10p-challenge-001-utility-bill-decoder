"""The agent harness hooks enforce the project's rules, so the rules themselves are tested."""

from __future__ import annotations

import importlib.util
import io
import json
import sys
from pathlib import Path
from types import ModuleType

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "harness.py"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("harness_under_test", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["harness_under_test"] = module
    spec.loader.exec_module(module)
    return module


harness = _load()


@pytest.fixture(autouse=True)
def _isolated_events(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(harness, "EVENTS", tmp_path / "events.jsonl")


@pytest.mark.parametrize(
    "path",
    ["output/level1.csv", "output/level2.csv", ".env", ".env.local", "samples/real/bill.png"],
)
def test_protected_paths_are_blocked(path: str) -> None:
    assert harness.violation(path, "x") is not None


@pytest.mark.parametrize(
    "path",
    [".env.example", "source/src/bill_decoder/domain/dates.py", "samples/synthetic/a.png"],
)
def test_ordinary_paths_are_allowed(path: str) -> None:
    assert harness.violation(path, "x = 1") is None


def test_model_outside_the_allow_list_is_blocked_in_source() -> None:
    reason = harness.violation("source/src/bill_decoder/a.py", 'MODEL = "gpt-4o"')
    assert reason is not None
    assert "gpt-4o" in reason


@pytest.mark.parametrize("model", sorted(harness.ALLOWED_MODELS))
def test_every_allowed_model_is_accepted(model: str) -> None:
    assert harness.violation("source/src/bill_decoder/a.py", f'MODEL = "{model}"') is None


def test_model_names_are_allowed_in_tests_that_check_rejection() -> None:
    assert harness.violation("source/tests/adapters/test_settings.py", '"gpt-4o"') is None


def _event(path: str, content: str = "x") -> dict[str, object]:
    return {"tool_name": "Write", "tool_input": {"file_path": path, "content": content}}


def test_guard_blocks_and_logs(capsys: pytest.CaptureFixture[str]) -> None:
    assert harness.guard(_event("output/level1.csv")) == 2
    assert "Blocked by project harness" in capsys.readouterr().err
    logged = json.loads(harness.EVENTS.read_text(encoding="utf-8").splitlines()[0])
    assert logged["kind"] == "guard_block"
    assert logged["path"] == "output/level1.csv"


def test_guard_allows_a_normal_edit() -> None:
    assert harness.guard(_event("source/src/bill_decoder/domain/dates.py", "x = 1")) == 0


def test_guard_reads_new_string_for_edits() -> None:
    event = {"tool_input": {"file_path": "source/src/a.py", "new_string": "m = 'gpt-4o'"}}
    assert harness.guard(event) == 2


def test_post_edit_ignores_non_python_and_outside_files() -> None:
    assert harness.post_edit({"tool_input": {"file_path": "README.md"}}) == 0
    assert harness.post_edit({"tool_input": {"file_path": str(Path("/elsewhere/a.py"))}}) == 0


def test_post_edit_reports_lint_failures(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    target = harness.SOURCE / "scripts" / "check.py"
    calls: list[tuple[str, ...]] = []

    def fake_run(command: tuple[str, ...], *_args: object) -> tuple[bool, str]:
        calls.append(command)
        return command[1] != "check", "E501 line too long"

    monkeypatch.setattr(harness, "run", fake_run)
    assert harness.post_edit({"tool_input": {"file_path": str(target)}}) == 2
    assert "E501" in capsys.readouterr().err
    assert calls[0][:2] == ("ruff", "format")
    assert Path(calls[0][2]) == Path("scripts/check.py")  # relative, so pyproject ignores apply


def test_post_edit_passes_when_lint_is_clean(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(harness, "run", lambda *_a, **_k: (True, ""))
    target = harness.SOURCE / "scripts" / "check.py"
    assert harness.post_edit({"tool_input": {"file_path": str(target)}}) == 0


def test_stop_does_nothing_when_no_code_changed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(harness, "code_changed", lambda: False)
    assert harness.stop({}) == 0


def test_stop_never_loops(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(harness, "code_changed", lambda: True)
    assert harness.stop({"stop_hook_active": True}) == 0


def test_stop_blocks_with_the_first_failing_gate(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(harness, "code_changed", lambda: True)
    monkeypatch.setattr(harness, "run", lambda command, *_a: (command[0] != "mypy", "boom"))
    assert harness.stop({}) == 0
    decision = json.loads(capsys.readouterr().out)
    assert decision["decision"] == "block"
    assert "[types]" in decision["reason"]


def test_stop_allows_finishing_when_the_gate_is_green(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(harness, "code_changed", lambda: True)
    monkeypatch.setattr(harness, "run", lambda *_a: (True, ""))
    assert harness.stop({}) == 0
    assert capsys.readouterr().out == ""
    assert json.loads(harness.EVENTS.read_text(encoding="utf-8"))["passed"] is True


def test_main_dispatches_and_survives_bad_input(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO("not json"))
    assert harness.main(["harness.py", "guard"]) == 0
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(_event("output/a.csv"))))
    assert harness.main(["harness.py", "guard"]) == 2


def test_main_rejects_unknown_subcommands(capsys: pytest.CaptureFixture[str]) -> None:
    assert harness.main(["harness.py", "bogus"]) == 64
    assert "usage" in capsys.readouterr().err
