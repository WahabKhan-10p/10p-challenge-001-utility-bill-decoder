"""Export this project's Claude Code transcripts as readable, redacted Markdown (guide §8.4).

Usage: python scripts/export_transcripts.py [--src <claude project folder>] [--dst <folder>]

Keeps: user prompts, assistant text, tool calls (name + input) and truncated tool results.
Drops: images, account/organisation metadata, internal bookkeeping lines.
Redacts: email addresses, API keys, the local home-folder path.
"""

from __future__ import annotations

import argparse
import json
import re
from collections.abc import Callable, Iterator
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1]
REPO_ROOT = SOURCE.parent
MAX_TOOL_CHARS = 1500
MAX_INPUT_CHARS = 1200
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_KEY = re.compile(r"sk-ant-[A-Za-z0-9_\-]+|AIza[A-Za-z0-9_\-]{20,}")
# Any user home folder, in Windows (C:\Users\x) or Git Bash (/c/Users/x) form.
_HOME = re.compile(r"(?:[A-Za-z]:|/[A-Za-z])?[\\/]+Users[\\/]+[^\\/\s\"'`]+", re.IGNORECASE)


def default_source() -> Path:
    """Claude Code stores a project's transcripts under ~/.claude/projects/<path-slug>/."""
    slug = re.sub(r"[^A-Za-z0-9]", "-", str(REPO_ROOT))
    return Path.home() / ".claude" / "projects" / slug


def redact(text: str) -> str:
    """Mask emails, API keys and the home-folder path."""
    return _HOME.sub("~", _KEY.sub("[secret]", _EMAIL.sub("[email]", text)))


def _clip(text: str, limit: int) -> str:
    return text if len(text) <= limit else f"{text[:limit]}\n… [{len(text) - limit} chars cut]"


def _text(block: dict[str, object]) -> str:
    return str(block.get("text", ""))


def _tool_use(block: dict[str, object]) -> str:
    args = json.dumps(block.get("input", {}), ensure_ascii=False, indent=1)
    return f"**Tool call `{block.get('name')}`**\n```json\n{_clip(args, MAX_INPUT_CHARS)}\n```"


def _tool_result(block: dict[str, object]) -> str:
    inner = block.get("content")
    parts = inner if isinstance(inner, list) else [inner]
    body = "\n".join(_block_text(part) for part in parts if part is not None)
    return f"**Tool result**\n```\n{_clip(body, MAX_TOOL_CHARS)}\n```"


def _image(_block: dict[str, object]) -> str:
    return "[image omitted]"


_RENDER: dict[str, Callable[[dict[str, object]], str]] = {
    "text": _text,
    "tool_use": _tool_use,
    "tool_result": _tool_result,
    "image": _image,
}


def _block_text(block: object) -> str:
    """Render one content block; images and unknown blocks become short placeholders."""
    if isinstance(block, str):
        return block
    if not isinstance(block, dict):
        return ""
    render = _RENDER.get(str(block.get("type")))
    return render(block) if render else ""


def _entries(path: Path) -> Iterator[tuple[str, str]]:
    """Yield (role, markdown) for each user/assistant message in a transcript file."""
    for line in path.read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        message = record.get("message") if record.get("type") in ("user", "assistant") else None
        if not isinstance(message, dict):
            continue
        content = message.get("content")
        blocks = content if isinstance(content, list) else [content]
        text = "\n\n".join(t for b in blocks if (t := _block_text(b).strip()))
        if text:
            yield str(message.get("role", record["type"])), text


def export(src: Path, dst: Path) -> list[Path]:
    """Write one Markdown file per session (subagent sessions included)."""
    dst.mkdir(parents=True, exist_ok=True)
    written = []
    for path in sorted(src.glob("*.jsonl")) + sorted(src.glob("*/subagents/*.jsonl")):
        lines = [f"# Claude Code session `{path.stem}`\n"]
        lines += [f"## {role}\n\n{text}\n" for role, text in _entries(path)]
        out = dst / f"{path.stem}.md"
        out.write_text(redact("\n".join(lines)), encoding="utf-8")
        written.append(out)
    return written


def main() -> int:
    """Export the transcripts and print a size report."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--src", type=Path, default=default_source())
    parser.add_argument("--dst", type=Path, default=SOURCE / "trajectory" / "coding-agent")
    args = parser.parse_args()
    for out in export(args.src, args.dst):
        print(f"{out.name}: {out.stat().st_size // 1024} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
