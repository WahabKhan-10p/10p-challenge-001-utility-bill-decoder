"""Run the full quality gate: python scripts/check.py  (exit code 0 only if every gate passes)."""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1]
BIN = Path(sys.executable).parent

GATES: list[tuple[str, list[str]]] = [
    ("format", ["ruff", "format", "--check", "."]),
    ("lint (incl. complexity <= 10, security rules)", ["ruff", "check", "."]),
    ("types (mypy --strict)", ["mypy", "src", "tests", "scripts"]),
    ("layer contracts", ["lint-imports"]),
    ("dead code", ["vulture"]),
    ("security lint (bandit)", ["bandit", "-c", "pyproject.toml", "-r", "src", "-ll", "-q"]),
    ("tests + coverage >= 85%", ["pytest"]),
    (
        "domain coverage >= 95%",
        ["coverage", "report", "--include=*/domain/*", "--fail-under=95", "--skip-covered"],
    ),
    ("dependency audit", ["pip-audit", "-r", "requirements.txt", "--progress-spinner", "off"]),
]


def main() -> int:
    """Run each gate in order and print a summary table."""
    results: list[tuple[str, bool, float]] = []
    for name, command in GATES:
        print(f"\n=== {name}: {' '.join(command)}", flush=True)
        started = time.monotonic()
        executable = str(BIN / command[0])
        completed = subprocess.run([executable, *command[1:]], cwd=SOURCE, check=False)
        results.append((name, completed.returncode == 0, time.monotonic() - started))
    print("\n=== Quality gate summary")
    for name, passed, seconds in results:
        print(f"  [{'PASS' if passed else 'FAIL'}] {name} ({seconds:.1f}s)")
    return 0 if all(passed for _, passed, _ in results) else 1


if __name__ == "__main__":
    sys.exit(main())
