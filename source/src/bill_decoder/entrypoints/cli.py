"""Command line: generate both CSVs from a folder of bills, or validate existing outputs."""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Sequence
from pathlib import Path

from bill_decoder.adapters.csv_files import (
    LEVEL1_FILE,
    LEVEL2_FILE,
    bill_images,
    read_rows,
    write_rows,
)
from bill_decoder.adapters.settings import Settings
from bill_decoder.application.csv_validator import Check, validate_submission
from bill_decoder.application.generate_submission import SubmissionResult
from bill_decoder.domain.errors import BillDecoderError, ConfigError
from bill_decoder.entrypoints.compose import build_app

EXIT_OK, EXIT_PARTIAL, EXIT_CONFIG, EXIT_INVALID = 0, 1, 2, 3
_log = logging.getLogger("bill_decoder")


def _parser(settings: Settings) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="bill-decoder", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    gen = commands.add_parser("generate", help="read bills and write level1.csv + level2.csv")
    gen.add_argument("--bills", type=Path, default=settings.bills_dir, help="folder of bill images")
    gen.add_argument(
        "--templates",
        type=Path,
        default=settings.templates_dir,
        help="folder with the level1.csv / level2.csv templates",
    )
    gen.add_argument("--out", type=Path, default=settings.output_dir, help="output folder")
    gen.add_argument("--refresh", action="store_true", help="ignore cached evidence")
    gen.add_argument(
        "--no-phrasing",
        action="store_true",
        help="use the deterministic template answers (no phrasing model)",
    )
    val = commands.add_parser("validate", help="validate existing output CSVs")
    val.add_argument("--templates", type=Path, default=settings.templates_dir)
    val.add_argument("--out", type=Path, default=settings.output_dir)
    return parser


def _out(message: str) -> None:
    sys.stdout.write(message + "\n")


def _report_checks(checks: Sequence[Check]) -> bool:
    _out("\nValidator:")
    for check in checks:
        mark = "PASS" if check.passed else "FAIL"
        _out(f"  [{mark}] {check.name}" + (f" ({check.detail})" if check.detail else ""))
    return all(check.passed for check in checks)


def _report_bills(result: SubmissionResult) -> None:
    _out("Bills:")
    for bill_id, outcome in result.outcomes.items():
        if outcome.reading is None:
            _out(f"  {bill_id}: FAILED - {outcome.error}")
            continue
        source = "cache" if outcome.reading.from_cache else "model"
        warnings = outcome.reading.warnings
        note = f"; {len(warnings)} warning(s): " + " | ".join(warnings) if warnings else ""
        _out(f"  {bill_id}: ok ({source}){note}")
    _out("Answers: " + ", ".join(f"{k}={v}" for k, v in sorted(result.answer_sources.items())))


def _generate(args: argparse.Namespace, settings: Settings) -> int:
    app = build_app(settings, phrasing=not args.no_phrasing)
    if not app.online:
        _out("Note: " + ConfigError.user_message + " Only cached bills can be read.")
    level1_t = read_rows(args.templates / LEVEL1_FILE)
    level2_t = read_rows(args.templates / LEVEL2_FILE)
    result = app.generate(level1_t, level2_t, bill_images(args.bills), refresh=args.refresh)
    write_rows(args.out / LEVEL1_FILE, result.level1_rows)
    write_rows(args.out / LEVEL2_FILE, result.level2_rows)
    _report_bills(result)
    _out(f"Wrote {args.out / LEVEL1_FILE} and {args.out / LEVEL2_FILE}")
    _out(f"Trajectory: {app.trajectory.path}")
    valid = _report_checks(
        validate_submission(level1_t, result.level1_rows, level2_t, result.level2_rows)
    )
    if not valid:
        return EXIT_INVALID
    return EXIT_PARTIAL if result.failed else EXIT_OK


def _validate(args: argparse.Namespace) -> int:
    checks = validate_submission(
        read_rows(args.templates / LEVEL1_FILE),
        read_rows(args.out / LEVEL1_FILE),
        read_rows(args.templates / LEVEL2_FILE),
        read_rows(args.out / LEVEL2_FILE),
    )
    return EXIT_OK if _report_checks(checks) else EXIT_INVALID


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point. Maps errors to friendly messages and exit codes in one place."""
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    settings = Settings()
    args = _parser(settings).parse_args(argv)
    try:
        return _generate(args, settings) if args.command == "generate" else _validate(args)
    except ConfigError as error:
        _log.debug("config error: %s", error)
        _out(error.user_message)
        return EXIT_CONFIG
    except BillDecoderError as error:
        _log.debug("error: %s", error)
        _out(error.user_message)
        return EXIT_PARTIAL
    except OSError as error:
        _out(f"Could not read or write a file: {error.strerror or type(error).__name__}")
        return EXIT_CONFIG


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
