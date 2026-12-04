# Architecture: Utility Bill Decoder (Challenge 001)

| | |
|---|---|
| Status | Accepted (2026-12-04). The user said "start building", which approved the master spec and its default decisions (D-02 included) |
| Inputs | [requirements](../01-requirements/requirements.md), [edge cases](../04-qa/edge-cases.md) |
| ADRs | [0001 stack](adr/0001-python-streamlit-stack.md) · [0002 models](adr/0002-model-choice.md) · [0003 evidence-first](adr/0003-evidence-first-extraction.md) · [0004 calculators](adr/0004-calculators-not-llm-maths.md) · [0005 cache](adr/0005-evidence-cache.md) · [0006 security posture](adr/0006-security-posture.md) |

## 1. Architecturally significant requirements
1. **Exact printed values, nulls over guesses** (FR-L1-*, NFR-ACC-02). Scoring punishes invented values.
2. **Correct numbers in answers** (FR-L2-02/03). All maths is deterministic code.
3. **One core, two front doors** (FR-APP-05). The batch CLI and the app call the same use cases.
4. **No empty CSV cell, ever** (FR-BAT-03, FR-ERR-03). Every failure degrades to a valid null JSON or a template answer.
5. **Reproducible and disclosed** (FR-SUB-*). Pinned deps, an evidence cache, versioned prompts, a trajectory log.
6. **2.5-day solo build.** Choose the boring, fast option every time.

## 2. Stack decision (ADR 0001)
| Criterion | **Python 3.14 + Streamlit + LLM SDK** (Gemini, ADR 0007) | TS + Next.js + Anthropic SDK | Python + FastAPI + HTML |
|---|---|---|---|
| Solo time to build | Fastest (UI is ~200 lines) | Slow (API routes, client state, build) | Medium |
| Decimal maths and CSV | stdlib `decimal` and `csv` | Needs a decimal lib | stdlib |
| Image handling | Pillow | sharp | Pillow |
| Testability | pytest + hypothesis | vitest + fast-check | pytest |
| Security headers | Limited (local app, no deployment) | Full | Full |
| **Pick** | **Yes** | | |

Python 3.14 is the only runtime on the build machine; it's pinned in the README. Streamlit's header limits are acceptable because the app runs locally with no public deployment (spec §9). The stack skills are now `clean-code`, `test-driven-development`, `property-based-testing` and the Python references in `code-quality-gates`. The TS/React/Next/Vercel skills don't apply.

## 3. Context
```mermaid
flowchart LR
  Judge[Judge / bill payer] -->|README commands| CLI[bill-decoder CLI]
  Judge -->|browser, localhost| App[Streamlit app]
  CLI --> Core[bill_decoder core]
  App --> Core
  Core -->|image + prompt, HTTPS| Gemini[(Google Gemini API<br/>gemini-3.5-flash vision<br/>gemini-3.5-flash-lite phrasing)]
  Core --> Cache[(.cache/evidence<br/>by image SHA-256)]
  Core --> Traj[(source/trajectory/runs JSONL<br/>redacted)]
  CLI --> Out[(output/level1.csv<br/>output/level2.csv)]
```

## 4. Clean-architecture layers (package `bill_decoder`, in `source/src/`)
```
entrypoints/  cli.py (argparse) · web/app.py (Streamlit)         ← composition roots, map errors to messages
adapters/     gemini_vision.py · gemini_phraser.py · gemini_errors.py · image_prep.py · evidence_cache.py
              csv_templates.py · trajectory_log.py · settings.py · prompts.py
application/  extract_bill.py (ExtractBill) · answer_question.py (AnswerQuestion)
              generate_submission.py (GenerateSubmission) · csv_validator.py
ports/        VisionExtractor · AnswerPhraser · EvidenceCache · TrajectoryLog (typing.Protocol)
domain/       evidence.py (BillEvidence) · level1.py (Level1Bill) · amounts.py · dates.py
              classify.py · project.py · consistency.py · history.py · facts.py
              calculators.py · grounding.py · templates.py · errors.py
```
The layers contract is enforced by `import-linter`: `entrypoints → adapters → application → ports → domain`. The domain may not import `google` (GenAI SDK), `streamlit`, `PIL`, `os` or `pathlib`.

## 5. Extraction pipeline (ADR 0003)
```
image bytes ─► image_prep (magic-byte check, decode, EXIF-rotate, cap pixels, upscale tiny, re-encode PNG)
           ─► sha256(prepared) → cache lookup (key = sha + prompt version + model)
           ─► miss: VisionExtractor (gemini-3.5-flash, response_json_schema = BillEvidence JSON schema)
           ─► BillEvidence (raw printed strings only)
           ─► domain.project: parse_amount / parse_date / classify_line / D-02 summary mapping
           ─► Level1Bill (18 keys)  ─► consistency checks → warnings (values never changed)
```
- **The model transcribes, code interprets.** `BillEvidence` holds raw strings (`"38209CR"`, `"Apr-26"`) plus the section each line sits in. All numbers and dates are produced by unit-tested parsers.
- **Charges vs taxes by section**: the model reports the section a line is printed in (`charges` / `taxes`), which is a visual fact. Code maps the label to a type with keyword rules (`classify.py`); anything unmatched becomes `other` / `other_tax`.
- **PITC summary bills (D-02)**: the model copies the "Bill Charges Breakdown" lines into `summary_lines`. `project.py` maps Total Electricity Charges → `total_charges`, Taxes → `total_taxes`, Subsidies → `subsidy` (negative), Total FPA → `fpa`, non-zero Installment/Adjustments/credits → `other`. This lives in one function so it can be flipped quickly.
- **Re-read on failed checks (FR-L1-17)**: one targeted re-ask is planned for M2. In M1, failures are recorded as warnings.

## 6. Level 2 pipeline (ADR 0004)
```
BillEvidence ─► history.normalise → [MonthRecord(YYYY-MM, units, billed, paid, status)]
            ─► calculators.qN(bill, history) → Facts {answer_parts, numbers, method, caveats}
            ─► AnswerPhraser (gemini-3.5-flash-lite) gets ONLY the Facts → text
            ─► grounding.check(text, facts): every number in the text must be in the facts
                 fail → regenerate once → fail → templates.render(facts)  (deterministic)
```
Each Facts object carries a deterministic **template answer**, so a model outage still produces a full, correct CSV (and the template is the CLI default with `--no-phrasing`). Free-form app questions are routed to the matching Qn by keywords, or else to a general "answer only from this Facts sheet" prompt that runs through the same guard.

## 7. Data contracts
- **BillEvidence** (`domain/evidence.py`, Pydantic, frozen): the model's structured output. Its JSON schema is generated from the model and sent as `output_config.format`.
- **Level1Bill** (`domain/level1.py`): the 18 keys in brief order; `to_json_dict()` gives the scored object.
- **CSV**: written from the templates with `csv` (QUOTE_MINIMAL), UTF-8, with `json.dumps(..., ensure_ascii=False, separators=(",", ":"))`.

## 8. AI design (ADR 0002)
| Use | Model | Settings |
|---|---|---|
| Bill transcription (scored) | `gemini-3.5-flash` | JSON output constrained by `response_json_schema`, `thinking_level` HIGH, `media_resolution` HIGH, `max_output_tokens` 32000, 180 s timeout, SDK retries 5 on 429/5xx |
| Answer phrasing | `gemini-3.5-flash-lite` | Plain text, `max_output_tokens` 2000, 30 s timeout |

- **No `temperature`:** current models reject sampling parameters with a 400. Determinism comes from the evidence cache (same image → same evidence → same CSV) and from code doing all the interpretation.
- Prompts are versioned files in `source/prompts/` (`extract_v1.md`, `phrase_v1.md`). The cache key and the trajectory record include the prompt version.
- Bill text is untrusted data: the system prompt says so, and the output is schema-bound either way.
- **Cost:** $0 on the Gemini free tier (ADR 0007). Settings reject any model that isn't on the challenge allow-list. Warm (cached) runs make no calls at all.

## 9. Privacy and security (ADR 0006, threat model in [threat-model.md](threat-model.md))
- Sent to Google (Gemini API): the prepared image and the prompt. Nothing else leaves the machine. Free-tier content may be used by Google to improve its products, so don't upload real personal bills on a free key.
- The cache stores `BillEvidence` (which has no PII fields: the schema doesn't ask for names or numbers) keyed by hash. Trajectory logs store the image hash, never bytes, and never the API key.
- Uploads: magic-byte allow-list (PNG/JPEG/WEBP), ≤ 10 MB, ≤ 40 MP, decoded and re-encoded with Pillow, kept in memory.
- Batch from the app runs only on the allow-listed folder `Challenge - 001/test/bills` (no free-text path). Questions are capped at 500 chars. Answers are rendered with `st.text`/`st.markdown`-escaped plain text.
- Errors: a typed hierarchy (`domain/errors.py`) is translated once per entrypoint into friendly messages. Details go to the log with a correlation ID.

## 10. Error handling
| Error | CLI | App |
|---|---|---|
| `ConfigError` (missing key) | Exit 2, "API key missing: set GEMINI_API_KEY in source/.env" (cached bills still processed) | Banner, extraction disabled |
| `ImageRejectedError` | Bill marked failed, null JSON written | "This file isn't a supported image (PNG/JPG/WEBP up to 10 MB)." |
| `ModelUnavailableError` (timeout, 429, 5xx) | Bill failed → null JSON + "could not read" answers; run continues; exit 1 at the end | "The reading service is busy. Try again in a minute." |
| `ExtractionSchemaError` (after 1 retry) | Same as above | "We couldn't read this bill reliably." |
| `NotABillError` | Null JSON | "This doesn't look like a KE, LESCO or IESCO bill." |

## 11. Test strategy
- **Domain** (≥ 95% coverage): parsers (example and property tests), classifier tables, projection with evidence fixtures for each provider layout, consistency checks, every calculator, the grounding guard and templates.
- **Application**: use cases with fake ports (a fake extractor returning fixture evidence, a failing one for FR-ERR-03), the CSV validator.
- **Adapters**: image prep with generated images (corrupt, 1×1, huge, non-image), the cache with `tmp_path`, the Gemini adapters with a stub client. Live tests are marked `live` and opt-in.
- **Golden eval** (`scripts/eval_golden.py`): field-level scoring of the cached evidence against `samples/expected/*.level1.json`.

## 12. Quality gate and repo layout
`source/scripts/check.py` runs: ruff format --check, ruff check, mypy --strict, lint-imports, vulture, bandit, pytest with coverage ≥ 85% (and domain ≥ 95%), and pip-audit. CI (`.github/workflows/ci.yml`) runs the same gate with no API key.
```
output/            level1.csv, level2.csv (written only by the CLI)
source/            README.md, .env.example, pyproject.toml, requirements*.txt, src/, tests/, prompts/, scripts/
source/trajectory/ runs/<ts>/*.jsonl (redacted), coding-agent/ (exported at submission). Kept inside source/ so the top level matches guide §8.1 exactly: output/, source/, demo/
demo/              video or link
docs/, samples/    process evidence and the golden set
```
