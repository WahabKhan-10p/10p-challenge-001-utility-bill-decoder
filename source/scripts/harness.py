"""Agent harness hooks: python scripts/harness.py <guard|post-edit|stop>  (event JSON on stdin).

Claude Code runs these as hooks, so the project's rules are enforced by code instead of being
only written in CLAUDE.md:

* ``guard``     (PreToolUse)  blocks edits to ``output/``, secrets and real bills, and refuses model
                               IDs that are not on the challenge allow-list.
* ``post-edit`` (PostToolUse) formats and lints each edited Python file, feeding errors back to
                               the agent immediately.
* ``stop``      (Stop)        runs the fast gate when code changed and keeps the agent working
                               until it is green.

Every decision is appended to ``trajectory/harness/events.jsonl`` (paths and outcomes only).
"""

from __future__ import annotations

import contextlib
import json
import re
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

SOURCE = Path(__file__).resolve().parents[1]
ROOT = SOURCE.parent
BIN = Path(sys.executable).parent
EVENTS = SOURCE / "trajectory" / "harness" / "events.jsonl"

PROTECTED = (
    (re.compile(r"(^|/)output/"), "output/ is written only by the solution (never hand-edit)"),
    (re.compile(r"(^|/)\.env($|\.(?!example$))"), "secrets live only in .env and are never edited"),
    (re.compile(r"(^|/)samples/real/"), "real personal bills are never read or written by agents"),
)
ALLOWED_MODELS = frozenset(
    {
        "claude-haiku-4-5",
        "gemini-3.5-flash",
        "gemini-3.5-flash-lite",
        "gemini-3.1-flash",
        "gemini-3.1-flash-lite",
        "gpt-4.1-mini",
        "gpt-5-mini",
    }
)
MODEL_ID = re.compile(r"\b(?:gpt|claude|gemini)-[a-z0-9]+(?:[.-][a-z0-9]+)*")
FAST_GATE: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("format", ("ruff", "format", "--check", ".")),
    ("lint", ("ruff", "check", ".")),
    ("types", ("mypy", "src", "tests", "scripts")),
    ("layers", ("lint-imports",)),
    ("tests", ("pytest", "-q", "--no-cov", "-x")),
)
CODE_DIRS = ("source/src/", "source/tests/", "source/scripts/")
MAX_FEEDBACK = 3000


def log_event(kind: str, **detail: object) -> None:
    """Append one JSON line describing a harness decision."""
    EVENTS.parent.mkdir(parents=True, exist_ok=True)
    record = {"ts": datetime.now(UTC).isoformat(timespec="seconds"), "kind": kind, **detail}
    with EVENTS.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")


def relative(path: str) -> str:
    """Return a project-relative, forward-slash path (best effort)."""
    candidate = Path(path)
    if not candidate.is_absolute():
        candidate = ROOT / candidate  # hooks may run from any directory
    with contextlib.suppress(ValueError, OSError):
        candidate = candidate.resolve().relative_to(ROOT)
    return candidate.as_posix()


def written_text(tool_input: dict[str, Any]) -> str:
    """Return the text an Edit/Write call would add."""
    return str(tool_input.get("content") or tool_input.get("new_string") or "")


def violation(path: str, text: str) -> str | None:
    """Return the reason a write is forbidden, or None when it is allowed."""
    for pattern, reason in PROTECTED:
        if pattern.search(path):
            return reason
    if path.startswith("source/src/"):
        unknown = sorted(set(MODEL_ID.findall(text)) - ALLOWED_MODELS)
        if unknown:
            return f"model not on the challenge allow-list: {', '.join(unknown)}"
    return None


def run(command: tuple[str, ...], cwd: Path = SOURCE) -> tuple[bool, str]:
    """Run a tool from the project's virtualenv and return (passed, output)."""
    executable = BIN / command[0]
    completed = subprocess.run(
        [str(executable), *command[1:]],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )
    return completed.returncode == 0, (completed.stdout + completed.stderr).strip()


def guard(event: dict[str, Any]) -> int:
    """PreToolUse: block forbidden writes (exit 2 returns the reason to the agent)."""
    tool_input = event.get("tool_input") or {}
    path = relative(str(tool_input.get("file_path", "")))
    reason = violation(path, written_text(tool_input))
    if reason is None:
        return 0
    log_event("guard_block", tool=event.get("tool_name"), path=path, reason=reason)
    print(f"Blocked by project harness: {reason} ({path}).", file=sys.stderr)
    return 2


def post_edit(event: dict[str, Any]) -> int:
    """PostToolUse: format, then lint, the edited Python file (exit 2 feeds errors back)."""
    path = Path(str((event.get("tool_input") or {}).get("file_path", "")))
    if path.suffix != ".py" or not path.is_relative_to(SOURCE):
        return 0
    target = str(path.relative_to(SOURCE))  # relative, so per-file-ignores in pyproject apply
    run(("ruff", "format", target))
    passed, output = run(("ruff", "check", target))
    log_event("post_edit", path=relative(str(path)), lint_passed=passed)
    if passed:
        return 0
    print(
        f"ruff found problems in {path.name}; fix them:\n{output[:MAX_FEEDBACK]}", file=sys.stderr
    )
    return 2


def code_changed() -> bool:
    """Return True when tracked or untracked code under source/ differs from HEAD."""
    git = shutil.which("git")
    if git is None:
        return False
    status = subprocess.run(
        [git, "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True, check=False
    ).stdout
    return any(line[3:].startswith(CODE_DIRS) for line in status.splitlines())


def stop(event: dict[str, Any]) -> int:
    """Stop: when code changed, run the fast gate and keep the agent working until it is green."""
    if event.get("stop_hook_active") or not code_changed():
        return 0
    failures: list[str] = []
    for name, command in FAST_GATE:
        passed, output = run(command)
        if not passed:
            failures.append(f"[{name}] {output[:MAX_FEEDBACK]}")
            break
    log_event("stop_gate", passed=not failures, failed=failures[0][:80] if failures else None)
    if not failures:
        return 0
    reason = "The fast quality gate is red; fix it before finishing:\n" + "\n".join(failures)
    print(json.dumps({"decision": "block", "reason": reason}))
    return 0


HOOKS = {"guard": guard, "post-edit": post_edit, "stop": stop}


def main(argv: list[str]) -> int:
    """Dispatch to the hook named on the command line."""
    args = argv[1:]
    if len(args) != 1 or args[0] not in HOOKS:
        print(f"usage: harness.py <{'|'.join(HOOKS)}>", file=sys.stderr)
        return 64
    try:
        event = json.loads(sys.stdin.read() or "{}")
    except json.JSONDecodeError:
        return 0  # never let a malformed event break the session
    return HOOKS[args[0]](event)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
