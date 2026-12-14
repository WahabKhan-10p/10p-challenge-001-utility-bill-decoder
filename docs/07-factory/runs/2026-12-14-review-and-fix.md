# Factory run: independent review and fix round (2026-12-14)

**Task:** M4b/QA pass on the finished bill decoder: independent security, QA and design review, then fix the verified defects.
**Orchestrator:** Claude Code, following `.claude/commands/factory.md` (the build step was skipped because the code already existed).
**Rule for this record:** items marked *verified* were reproduced or read by the orchestrator, not just reported by an agent.

## Agents that ran
| Agent | Mode | Result |
|---|---|---|
| security-auditor | read-only, parallel | 0 Critical, 0 High, 3 Medium, 4 Low. bandit (`-ll`): 0 issues. pip-audit: no known vulnerabilities. |
| qa-evaluator | read-only, parallel | 320 tests passed, 97.89% coverage, CSV validator 6/6 PASS. Requirement-to-test traceability table, edge-case coverage, 10 gaps. |
| design-reviewer | read-only, parallel | 0 Critical/High. `lint-imports`: 3 contracts kept, 0 broken. mypy, ruff, vulture clean. 7 findings (3 Medium, 4 Low). |
| tdd-builder | edits, after triage | Fixed 5 verified defects test-first. |

## Findings I verified before acting
1. **Sign misparse (QA gap 3), verified by running it:** `parse_amount('\u22120.53')` returned +0.53, `'0.53-'` returned +0.53, `'CR 5'` returned +5. A credit would silently become a charge.
2. **Batch could abort on an unexpected exception (QA gap 2), verified by reading:** `_read` caught only `BillDecoderError`; `_answer_row` had no protection.
3. **Generate button had no abuse limit (design F1 / security M1), verified by grep:** only reads and questions used `_within_limit`.
4. **Typed questions logged verbatim (design F3 / security L1), verified by reading:** `redact()` strips only API keys and 9+ digit runs.
5. **Dead duplicate `cache_namespace` (design F4), verified by grep.**
Also confirmed by grep: the "targeted re-read" for failed consistency checks (FR-L1-17) exists only in a docstring and is not implemented.
The design reviewer's line numbers were unreliable (for example `settings.py:572` is really line 61), so every finding was re-checked against the code.

## Fixes (tdd-builder, test-first)
- `amounts.py`: Unicode minus, en/em dash, trailing minus and `CR` prefix now parse negative; `Rs.3,716/-` stays positive.
- `generate_submission.py`: an unexpected error in reading a bill or building an answer now falls back to a null bill / the unreadable answer, so the CSV pair is always complete.
- `web/app.py`: `MAX_GENERATES_PER_SESSION = 3`.
- `gemini_phraser.py`: trajectory records `question_sha256` and `question_len`, not the text.
- Removed the unused `cache_namespace` from the port and `GeminiVisionExtractor`.
Diff: 11 files, +92 / -21. Tests: 320 -> 330 (10 new or replaced).

## Verification by the orchestrator
- Full gate `python scripts/check.py`: **9 of 9 PASS** (330 tests, domain coverage 99%).
- `output/` untouched (git shows no change).
- Offline regeneration (`--no-phrasing`) from the shipped cache:
  - `level1.csv` **byte-identical** to the committed file (sha256 prefix `dbf90d12b47a1ebe`).
  - `level2.csv` hash `93c95b0415d8a53b` is identical between the ORIGINAL code (git HEAD in a worktree) and the NEW code, so the fixes changed no scored output. The committed `level2.csv` differs from a no-phrasing run because it used AI-phrased answers.
- The project's own stop-gate hook caught 3 lint errors in the builder's in-progress edits (two blind `except Exception` and one long docstring line); they were fixed before the final gate.

## Left open (not fixed this round)
- No global/per-IP spend cap (limits are per Streamlit session and reset on refresh).
- Generate flow is duplicated between the CLI and the app (`cli.py` and `_render_generate`).
- FR-L1-17 targeted re-read is not implemented; FR-L1-08, FR-L1-09, FR-APP-04 and prompt injection (EC-19) have no tests.
- `parse_amount` still reads `1.234,56` as 1.234 and `1,2` as 12 (not changed).
- Q1 on an all-null bill asserts a standard connection with no data (QA gap 6).
- Committed coding-agent transcripts contain a GitHub handle and a Windows username: scrub before submission.
- Requested model `gemini-3.5-flash` is served as `gemini-3.6-flash` (disclosed in the README).

## Human decisions still needed
Merge/commit of these changes, and which open items to fix before the challenge submission.
