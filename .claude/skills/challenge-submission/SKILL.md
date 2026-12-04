---
name: challenge-submission
description: Challenge 001 submission contract — output/ source/ demo/ structure, level1.csv & level2.csv format rules and validator, README (exact versions, run commands, AI usage disclosure), .env.example, LLM trajectory & prompt capture, demo script. Use when generating CSVs, writing the README, setting up logging of prompts, packaging, or doing the final submission check.
---

# Submission contract

Source of truth: `docs/00-brief/brief.md` §8–9. Deadline **Sun 06/12/2026 23:59 PKT**. Late submissions aren't accepted. Plan to submit a working version by **Sat night** and resubmit improvements (only the latest counts).

## Repo layout (mirrors the required submission, so the GitHub link is the submission)
```
/output/level1.csv, level2.csv      ← written ONLY by the solution's batch command
/source/README.md, .env.example, app + solution code, prompts/, tests/
/demo/demo.mp4 (≤3 min) or a link in the README
/source/trajectory/                  ← LLM interaction history (kept in source/ so the top level is exactly output/ source/ demo/)
```
Planning docs (`docs/`) and `.claude/` can stay at the root; they're evidence of the AI design process.

## CSV rules: enforce them with a validator script, not by eye
- Read the **templates** in `Challenge - 001/test/csv/` and write to `output/` with a real CSV library (Python `csv` with `QUOTE_MINIMAL`, or equivalent). Encode as UTF-8 (no BOM unless the template has one; match the template).
- Same header, same row count (10 / 120) and order. `bill_id`, `question_id` and `question` are byte-identical to the template.
- level1 json: `json.dumps(obj, ensure_ascii=False, separators=(",", ":"))` → one line; the CSV library doubles the quotes.
- **No empty cells.** If extraction fails for a bill, still write a schema-valid JSON object with nulls (never an empty cell). If answering fails, write the deterministic template answer that states the data is unavailable.
- Validator checks: header, counts, order, ids unchanged, every json cell parses, has all 18 keys with correct types and enums, has no PII-looking keys, answers are non-empty. Run it at the end of every batch run and in tests.

## README.md (in `source/`) must contain
1. Runtime version (e.g. Python 3.12.x / Node 22.x) and dependencies with **exact pinned versions** (a lock file).
2. Setup: clone, create the env, install, `cp .env.example .env`, set the key.
3. **Exact** command to start the app.
4. **Exact** command to generate both CSVs from a folder of bills (default: the test folder → `output/`).
5. **AI usage:** (a) models/APIs/services used by the solution (provider, exact model ID, what each does, local OCR if any); (b) AI tools used to write the code (Claude Code + model; list any others); write "none" for an unused category. **Must match the code.** Grep the code for SDK imports before submitting.
6. Key design decisions (link the ADRs) and known limitations (the interpretation choices from `level1-extraction` and `level2-answering`).
7. Prohibited services were not used (no Azure prebuilt-invoice, Textract AnalyzeExpense, Mindee…).

## .env.example
Every variable the code reads (grep for `os.environ`/`process.env`). Real non-secret values for the provider and model name, placeholders for keys. Never `.env`.

## Trajectory and prompts (required by §8.4; set this up on day 1, it can't be reconstructed later)
- **AI API prompts:** prompts live as versioned files in `source/prompts/`. The code loads them from there, so what's in the repo is what runs.
- **LLM interaction history (runtime):** the batch run writes `source/trajectory/runs/<timestamp>/<bill_id>.jsonl` with the prompt version, model, request params, the model's raw response, latency and token usage. **Redact first:** no image bytes (store the SHA-256 instead), no API keys. Bills are already redacted by the organisers, but still never log PII-looking strings the model returns.
- **Coding-agent prompts:** export the Claude Code session transcripts for this project (`~/.claude/projects/<project-slug>/*.jsonl`) into `source/trajectory/coding-agent/` at submission time, plus a short `source/trajectory/README.md` that maps the phases to the sessions. Scan them for secrets before committing.

## Demo (≤3 min, all text readable)
Start the app → upload a bill (image visible) → Level 1 details → 2–3 questions → run CSV generation for the test folder → show `output/` and the validator passing.

## Final gate
Run `/submit-check`. Nothing is "done" without validator output, a clean-clone install run, and `git ls-files` showing no `.env`.
