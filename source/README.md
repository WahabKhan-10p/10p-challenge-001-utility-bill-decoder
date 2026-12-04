# Utility Bill Decoder (10Pearls App Challenge 001)

Reads Pakistani electricity bills (K-Electric, LESCO, IESCO) from a photo or scan. It extracts the 18 Level 1 fields as exact JSON and answers the 12 Level 2 questions. A Streamlit app does the same for one bill at a time: upload, see the image and details, ask questions, and generate the CSVs.

**Model used:** Google **Gemini 3.5 Flash** (`gemini-3.5-flash`) reads the bill, and **Gemini 3.5 Flash-Lite** (`gemini-3.5-flash-lite`) phrases the answers. Both are on the challenge's allowed list, and the code refuses any other model (see [AI usage](#ai-usage)).

## Quick start

Requirements: **Python 3.14** (tested on 3.14.7) and a free Gemini API key from <https://aistudio.google.com> ("Get API key").

```bash
cd source
python -m venv .venv
# Windows: .venv\Scripts\activate      macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pip install --no-deps -e .
cp .env.example .env               # then set GEMINI_API_KEY=... in .env
```

### Generate the two CSVs (batch)

The default folders assume the challenge data sits next to `source/`, i.e. `../Challenge - 001/test/bills` and `../Challenge - 001/test/csv`. Otherwise pass them:

```bash
python -m bill_decoder generate --bills "<path>/test/bills" --templates "<path>/test/csv" --out ../output
python -m bill_decoder validate --templates "<path>/test/csv" --out ../output
```

`generate` writes `output/level1.csv` and `output/level2.csv`, prints a per-bill report and runs the validator: headers, bill IDs and row order match the templates, there are no empty cells, and every JSON has all 18 keys.

Exit codes: `0` all good, `1` some bills could not be read (they get an all-`null` JSON and "could not read" answers), `2` configuration problem (e.g. no API key), `3` invalid output.

Options:
- `--refresh` re-reads bills, ignoring the cache.
- `--no-phrasing` uses the deterministic template answers only.

**Offline reproduction:** `cache/evidence/` ships the model's transcription of every bill, keyed by image hash, prompt version and model. With it, `generate` reproduces `level1.csv` exactly **without an API key or any network call**. Without a key, Level 2 falls back to the template wording; the numbers are identical, because code computes them.

### Run the app

```bash
streamlit run src/bill_decoder/entrypoints/web/app.py
```

The app opens at <http://localhost:8501>. Upload a bill or pick a sample (the test and training folders, if present). It shows the image, the Level 1 details and any consistency warnings. You can then ask the 12 standard questions or your own. The sidebar's **Generate** button runs the same batch use case and offers both CSVs for download. Errors are shown as friendly messages with a reference ID, never as stack traces.

### Tests and quality gate

```bash
pip install -r requirements-dev.txt
python scripts/check.py
```

The gate runs 9 checks, all passing on the submitted code:
1. ruff format
2. ruff lint (complexity ≤ 10, security rules)
3. mypy `--strict`
4. import-linter layer contracts
5. vulture dead code
6. bandit
7. pytest with 291 tests and ≥ 85% coverage (currently ~97%)
8. domain coverage ≥ 95% (currently ~99%)
9. pip-audit

## Configuration (`.env`)

| Variable | Default | Meaning |
|---|---|---|
| `GEMINI_API_KEY` | (none) | Google AI Studio key. Without it, cached bills still work. |
| `EXTRACTION_MODEL` | `gemini-3.5-flash` | Must be on the allow-list: `gemini-3.5-flash`, `gemini-3.5-flash-lite`, `gemini-3.1-flash`, `gemini-3.1-flash-lite`. |
| `PHRASING_MODEL` | `gemini-3.5-flash-lite` | Same allow-list. |
| `EXTRACTION_PROMPT_VERSION` / `PHRASING_PROMPT_VERSION` | `extract_v3` / `phrase_v1` | Files in `prompts/`. |
| `MAX_CONCURRENCY` | `2` | Bills read in parallel (kept low for free-tier rate limits). |
| `EXTRACTION_TIMEOUT_SECONDS` / `PHRASING_TIMEOUT_SECONDS` | `180` / `30` | Per-call timeouts. The SDK retries 429/5xx up to 5 times with backoff. |
| `BILLS_DIR`, `TRAIN_BILLS_DIR`, `TEMPLATES_DIR`, `OUTPUT_DIR` | `../Challenge - 001/...`, `../output` | Folders for the CLI defaults and the app. |
| `CACHE_DIR`, `TRAJECTORY_DIR`, `PROMPTS_DIR` | `cache/evidence`, `trajectory/runs`, `prompts` | Pipeline storage. |

## How it works

"The model transcribes; code interprets." There is one core with two front doors: the CLI and the app call the same use cases.

```
image → prepare (magic-byte check, size/pixel caps, EXIF rotate, re-encode, SHA-256)
      → evidence cache hit?  ── yes ──────────────────────────────┐
      → no: Gemini 3.5 Flash transcribes printed strings into a    │
            schema-validated BillEvidence JSON (retry once if      │
            invalid) → cache                                       ▼
      → domain code (pure, fully unit-tested): parse amounts ("3,430.24", "38209CR"),
        dates, months; classify charge/tax lines; project to the 18-key Level 1 JSON;
        consistency checks → warnings (printed values are never "corrected")
      → Level 2: 12 deterministic calculators turn the evidence into Facts
        → Gemini 3.5 Flash-Lite rewords the Facts → grounding guard rejects any number
          not in the Facts → otherwise the template answer is used
      → CSVs written in template order → validator
```

- **Never invent.** A value that isn't printed, is covered by a grey box, or is unreadable becomes `null`.
- **Deterministic maths.** Every number in a Level 2 answer is computed in code: averages, trends, seasonal comparisons, late-payment differences and estimates. The LLM only phrases it, and a guard checks the phrasing.
- **Clean architecture.** `domain` (pure) ← `ports` ← `application` (use cases) ← `adapters` (Gemini, Pillow, files) ← `entrypoints` (CLI, Streamlit). import-linter enforces this.
- Design records are in `docs/` when the full repo is included: requirements, architecture, ADRs 0001–0007, threat model, edge cases and test plan.

### Interpretation decisions (documented, applied consistently)

- **LESCO/IESCO summary bills:** PITC bills print only a summary breakdown, not itemised lines. `total_charges` is Total Electricity Charges and `total_taxes` is Taxes. `charges` lists the non-zero component lines (Subsidies → `subsidy`, Total FPA → `fpa`, any installment or adjustment → `other`). `taxes` is `[]` unless the bill prints itemised tax lines.
- **`current_bill`:** taken as printed. LESCO prints Current Bill excluding Total FPA, so charges + taxes may exceed it. This is flagged as a warning, not changed.
- **`payable_after_due_date`:** the highest late amount printed, per the brief.
- **Taxes:** "GST on FPA" is `gst`, "ED on FPA" is `electricity_duty`, and extra, further or other taxes are `other_tax`.
- **Readings:** time-of-use bills with several registers have no single previous/current pair, so those fields are `null`. Readings printed with decimals are kept.

## AI usage

**Models the code calls** (the complete list, matching `src/bill_decoder/adapters/settings.py`):

| Model | Provider / SDK | Used for |
|---|---|---|
| `gemini-3.5-flash` | Google Gemini API via `google-genai` 3.7.0 | Reading the bill image into `BillEvidence` JSON. Settings: `response_json_schema`, `thinking_level=HIGH`, `media_resolution=HIGH`, default sampling. |
| `gemini-3.5-flash-lite` | Google Gemini API via `google-genai` 3.7.0 | Rewording code-computed answers into plain English; guarded and optional. |

- **No other AI service is called:** no OCR service, and no invoice or receipt extraction API. `Settings` rejects any model outside the challenge allow-list at start-up, and tests cover this.
- **Model routing note:** Google currently serves `gemini-3.5-flash` requests with `gemini-3.6-flash`. The run logs record both the requested model and the `served_by` version.
- **Prompts** are versioned files in `prompts/`: `extract_v1.md` to `extract_v3.md` for extraction (v2 adds a rule for history rows printed over the column header; v3 describes the itemised LESCO layout), and `phrase_v1.md` for phrasing. The cache namespace includes the prompt version and model, so a prompt change never mixes results.
- **Runtime LLM trajectory:** `trajectory/runs/*.jsonl` holds one line per model call. Each line records the model, prompt version, image SHA-256 (never the image), parameters, latency, token usage, outcome and parsed output. API keys and long identifier-like numbers are redacted.
- **Free-tier privacy:** on the Gemini free tier, Google may use submitted content to improve its products. The challenge bills have their personal data grey-boxed. Don't upload real personal bills to a free-tier deployment.

**AI coding assistant:** the solution was designed and built with **Claude Code** (Anthropic, Claude Opus 5.5) as a pair programmer.
- It followed phase gates (requirements → edge cases → architecture → plan → TDD build → QA), and each phase document was reviewed by me.
- It wrote most of the code and tests under my direction. I made the decisions: stack, the model switch to the allowed list, and interpretation rules. I also reviewed the outputs against the bill images.
- The coding-agent transcripts (redacted) and the project instructions it worked from (`CLAUDE.md`) are in `trajectory/coding-agent/`.

## Security and privacy

- **Uploads:** magic-byte allow-list (PNG/JPEG/WEBP), 10 MB and pixel-count caps, decompression-bomb guard, EXIF rotation, then re-encoded before use. Uploads are never written to disk; only the evidence cache, keyed by hash, is kept.
- **Model output** is rendered as escaped plain text, never as HTML. Text printed on the bill is treated as data, not instructions, in the prompt.
- **Abuse limits:** per-session limits on reads and questions, and a question-length cap. Batch generation only reads from allow-listed folders configured server-side; there's no free-text path. Streamlit listens on localhost, with XSRF protection on and error details hidden.
- **Secrets:** the key lives only in `.env` (not included in the submission). `.env.example` has placeholders. No personal identifiers are extracted, logged or written.

## Limitations

- Accuracy depends on photo quality. Crumpled or folded photos can hide a history row or a digit; the prompt and the consistency checks reduce this but can't remove it.
- Free-tier limits: the Gemini free tier currently allows about **20 requests per day** for `gemini-3.5-flash`, enough for one cold 10-bill run plus a few retries. Use the shipped `cache/evidence/` (no calls at all) or a billed key for repeated cold runs. Warm runs are instant.
- Only KE, LESCO and IESCO layouts are covered. Other DISCOs (PITC format) will probably work but aren't tested.

## Project layout

```
source/
  src/bill_decoder/
    domain/        pure logic: evidence model, parsers, classifiers, projection, checks, calculators, grounding guard
    ports/         interfaces (extractor, phraser, cache, trajectory)
    application/   use cases: ExtractBill, AnswerQuestion, GenerateSubmission, CSV validator
    adapters/      Gemini vision + phraser, image prep, cache, CSV files, settings, trajectory log
    entrypoints/   CLI (python -m bill_decoder) and Streamlit app
  prompts/         versioned prompts
  tests/           291 tests (unit, property-based, adapter with stub clients, CLI, headless app)
  scripts/         check.py (quality gate), package.py (builds the submission ZIP), export_transcripts.py
  cache/evidence/  model transcriptions per bill (enables offline reproduction)
  trajectory/      runs/ (runtime LLM log) and coding-agent/ (Claude Code transcripts)
```
