"""Build the submission ZIP (output/ + source/ + optional demo/) and verify it.

Usage: python scripts/package.py [--zip <path>]

The ZIP is built from an allow-list, so .env, .venv, caches of tools and binaries can't slip in.
It refuses to build (exit 1) when a pre-flight check fails:
- output/level1.csv and level2.csv missing or invalid against the templates;
- README.md or .env.example missing, or .env.example without GEMINI_API_KEY;
- anything that looks like a real API key in a packaged text file;
- a model id in the code that is not on the challenge allow-list.
"""

from __future__ import annotations

import argparse
import re
import sys
import zipfile
from collections.abc import Iterator
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1]
REPO_ROOT = SOURCE.parent
sys.path.insert(0, str(SOURCE / "src"))

from bill_decoder.adapters.csv_files import LEVEL1_FILE, LEVEL2_FILE, read_rows  # noqa: E402
from bill_decoder.adapters.settings import ALLOWED_MODELS, Settings  # noqa: E402
from bill_decoder.application.csv_validator import validate_submission  # noqa: E402

SOURCE_FILES = ("README.md", "pyproject.toml", "requirements.txt", "requirements-dev.txt")
SOURCE_DIRS = ("src", "tests", "scripts", "prompts", "trajectory", "cache/evidence", ".streamlit")
SOURCE_SUFFIXES = {".py", ".md", ".toml", ".txt", ".json", ".jsonl", ".csv", ".typed"}
DEMO_SUFFIXES = {".mp4", ".webm", ".mov"}
_REAL_KEY = re.compile(r"sk-ant-api[0-9A-Za-z_\-]{20,}|AIza[0-9A-Za-z_\-]{30,}")
_MODEL_ID = re.compile(
    r"\b(?:gemini|claude|gpt)-[0-9][0-9a-z.\-]*|\bclaude-[a-z]+-[0-9][0-9a-z.\-]*"
)


def _source_files() -> Iterator[tuple[Path, str]]:
    """(file on disk, path inside the ZIP) for every source file on the allow-list."""
    for name in (*SOURCE_FILES, ".env.example"):
        yield SOURCE / name, f"source/{name}"
    for folder in SOURCE_DIRS:
        for path in sorted((SOURCE / folder).rglob("*")):
            if path.is_file() and not _is_build_output(path) and _packable(path):
                yield path, f"source/{path.relative_to(SOURCE).as_posix()}"


def _is_build_output(path: Path) -> bool:
    """__pycache__ and pip's *.egg-info are generated (the guide forbids build output)."""
    return any(part == "__pycache__" or part.endswith(".egg-info") for part in path.parts)


def _packable(path: Path) -> bool:
    return path.suffix in SOURCE_SUFFIXES or path.name == ".gitkeep"


def _all_files() -> list[tuple[Path, str]]:
    files = [(REPO_ROOT / "output" / n, f"output/{n}") for n in (LEVEL1_FILE, LEVEL2_FILE)]
    files += list(_source_files())
    demo = REPO_ROOT / "demo"
    if demo.is_dir():
        files += [
            (p, f"demo/{p.name}") for p in sorted(demo.iterdir()) if p.suffix in DEMO_SUFFIXES
        ]
    return files


def _csv_problems(settings: Settings) -> list[str]:
    out = REPO_ROOT / "output"
    checks = validate_submission(
        read_rows(settings.templates_dir / LEVEL1_FILE),
        read_rows(out / LEVEL1_FILE),
        read_rows(settings.templates_dir / LEVEL2_FILE),
        read_rows(out / LEVEL2_FILE),
    )
    return [f"CSV check failed: {c.name} {c.detail}" for c in checks if not c.passed]


def _text_problems(files: list[tuple[Path, str]]) -> list[str]:
    problems = []
    for path, arcname in files:
        if path.suffix in DEMO_SUFFIXES or not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if _REAL_KEY.search(text):
            problems.append(f"{arcname}: contains something that looks like a real API key")
        if arcname.startswith("source/src/"):
            bad = {m for m in _MODEL_ID.findall(text) if m not in ALLOWED_MODELS}
            problems += [f"{arcname}: model id {m!r} is not on the allow-list" for m in bad]
    return problems


def preflight(files: list[tuple[Path, str]]) -> list[str]:
    """Every reason the ZIP must not be built; empty means good to go."""
    problems = [f"missing: {arc}" for path, arc in files if not path.is_file()]
    if problems:
        return problems
    example = (SOURCE / ".env.example").read_text(encoding="utf-8")
    if "GEMINI_API_KEY" not in example:
        problems.append(".env.example must list GEMINI_API_KEY (see README Configuration)")
    if any(arc.endswith((".env", ".venv")) or "/.venv/" in arc for _, arc in files):
        problems.append("a .env or .venv path would be packaged")
    return problems + _text_problems(files) + _csv_problems(Settings())


def build(zip_path: Path, files: list[tuple[Path, str]]) -> None:
    """Write the ZIP (deflated) from the checked file list."""
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path, arcname in files:
            archive.write(path, arcname)


def main() -> int:
    """Pre-flight, build, then report what went in."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--zip", type=Path, default=REPO_ROOT / "submission" / "submission.zip")
    args = parser.parse_args()
    files = _all_files()
    problems = preflight(files)
    if problems:
        print("NOT PACKAGED:\n  " + "\n  ".join(problems))
        return 1
    build(args.zip, files)
    tops = sorted({arc.split("/")[0] for _, arc in files})
    size_kb = args.zip.stat().st_size // 1024
    print(f"Wrote {args.zip} ({size_kb} KB, {len(files)} files; top level: {', '.join(tops)})")
    if "demo" not in tops:
        print("Note: no demo/ video found (optional, +5 points when >= 500 KB).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
