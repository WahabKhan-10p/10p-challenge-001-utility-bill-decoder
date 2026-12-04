# 10Pearls App Challenge 001: Utility Bill Decoder

## Context
- **Challenge:** 10Pearls App Challenge 001, individual entry. Opens Fri 4 Dec 2026. **Deadline Sun 6 Dec 2026, 11:59 PM PKT** (late submissions aren't accepted; resubmission is allowed and the latest counts).
- **Brief:** [docs/00-brief/brief.md](docs/00-brief/brief.md), transcribed from `Challenge - 001/AI App Challenge — Participant Guide.docx` (the guide wins on any conflict).
- **Data:** `Challenge - 001/train/bills/` (5 bills, no labels) · `Challenge - 001/test/bills/` (10 scored bills) · `Challenge - 001/test/csv/level1.csv`, `level2.csv` (templates).
- **What's scored:**
  1. **Level 1:** an exact JSON of 18 fields per bill → `output/level1.csv`. Invented values are penalised; a correct null is rewarded.
  2. **Level 2:** 12 fixed questions × 10 bills → `output/level2.csv`, with numbers checked.
  3. **App:** upload → show image → show the Level 1 details → ask questions → generate the CSVs → clear errors.
  4. Engineering quality, AI design, and reproducibility from the README (including AI usage disclosure and the LLM trajectory).
- **Inputs:** K-Electric (`KESC_*` files, provider `KE`), LESCO and IESCO bills as **PNG/JPG** scans, screenshots or photos. Some are tilted, some partly in Urdu, with PII covered by grey boxes.
- **Status:** brief received 2026-12-04. Next: `/requirements`.

## Working agreement (phase gates)
Each phase produces a document. Don't start a phase until the one before it is approved by the user.

| # | Phase | Command | Output |
|---|-------|---------|--------|
| 0 | Capture brief | done | `docs/00-brief/brief.md` |
| 1 | Requirements | `/requirements` | `docs/01-requirements/requirements.md` |
| 2 | Edge cases | `/edge-cases` | `docs/04-qa/edge-cases.md` |
| 2b | Golden set | `/golden` | `samples/expected/*.json` (user-verified) |
| 3 | Architecture | `/architect` | `docs/02-architecture/architecture.md` + ADRs |
| 4 | UX design | `/design-ux` | `docs/03-design/ux-spec.md` |
| 5 | Build plan | `/plan` | `docs/05-plan/plan.md` |
| 6 | Build (TDD) | `/build <task>` | code + tests |
| 7 | QA | `/qa` | `docs/04-qa/test-plan.md` + eval results |
| 8 | Review | `/review` (runs `/quality-gate`) | review findings fixed |
| 8b | Security audit | `/security-audit` | `docs/04-qa/security-report.md` (VAPT-ready verdict) |
| 9 | Submission check | `/submit-check` | `docs/06-submission/checklist.md` |

Time is short. Priorities, in order: **(1) a valid, complete CSV pair from the batch pipeline → (2) extraction accuracy → (3) Level 2 correctness → (4) the app on the same core → (5) the submission package → (6) stretch goals.** Aim for a safety-net submission by Saturday night.

## Skill routing
Project skills (written for this challenge; read them first):
- `pk-bill-domain`: KE/LESCO/IESCO layouts, glossary, traps. Use it for any bill reading.
- `level1-extraction`: the scored JSON contract, the evidence-first pipeline, validation, eval.
- `level2-answering`: the 12 questions, calculators in code, grounding guard, rubric.
- `challenge-submission`: the output/source/demo layout, CSV rules, README, AI usage, trajectory.
- `code-quality-gates`: the enforced quality standard (format, lint, strict types, complexity ≤ 10, layer contract, dead code, coverage ≥ 85% overall and ≥ 95% domain, CI) plus coding conventions. Run `/quality-gate` at any time.
- `appsec-vapt`: threat model, OWASP Top 10 + LLM Top 10 controls, upload hardening, headers, scan toolchain. Security is designed in from /requirements, not bolted on.

Generic skills:
- **Requirements:** `requirements-writing`, `ask-questions-if-underspecified`, `brainstorming`
- **Architecture:** `senior-architect`, `architecture-designer`, `architecture-patterns`, `software-architecture`, `architecture-decision-records`, `api-design-principles`
- **AI:** `claude-api` (model IDs and pricing; never from memory), `prompt-engineer`, `llm-evaluation`
- **Coding:** `code-quality-gates`, `clean-code`, `test-driven-development`, `secure-code-guardian`, `improve-codebase-architecture`, `systematic-debugging`, `property-based-testing`. Stack skills (`typescript-pro`, `react-expert`, `nextjs-developer`, `vercel-*`) apply only if `/architect` picks a TS stack. If it picks Python, swap them for Python skills.
- **UI/UX:** `ui-ux-pro-max`, `ui-ux-designer`, `frontend-design`, `ui-states`, `ux-copy`, `interaction-design`, `responsive-design`, `web-design-guidelines`, `ux-audit`
- **Security:** `appsec-vapt`, `secure-code-guardian`, `sharp-edges`, and the built-in `/security-review` for diffs
- **QA:** `test-master`, `testing-qa`, `playwright-expert`, `webapp-testing`, `e2e-testing-patterns`, `sharp-edges`
- **Process:** `writing-plans`, `verification-before-completion`, `code-reviewer`, and the built-in `/simplify` (cleanup) and `/code-review` (bug hunt) on diffs

## Engineering principles
- **One core, two front doors:** the batch CLI (writes the CSVs) and the app call the same use cases. No logic is duplicated in the UI.
- **Clean architecture:** the domain (evidence model, parsers, classifiers, validators, Level 2 calculators) has no dependency on frameworks, the LLM SDK, the filesystem or the UI. The LLM, image handling, cache and trajectory log sit behind ports.
- **The model transcribes; code interprets.** The vision model returns printed strings in a schema-validated `BillEvidence`. Code turns them into numbers and dates (commas, `CR` → negative, 2-digit years), classifies lines by section, and projects them to the Level 1 JSON.
- **Never invent:** if a value is absent, under a grey box or unreadable, it's `null`. Flag consistency failures; never "correct" printed values.
- **Deterministic maths:** every Level 2 number comes from a tested calculator. The LLM only phrases answers from computed facts, and a guard rejects any number that isn't in those facts. A template fallback exists so no CSV cell is ever empty.
- **Determinism and cost:** cache the evidence by image hash; temperature 0; prompts are versioned files.
- **TDD and eval:** failing test first for domain code. The golden set (the 5 training bills, user-verified) is scored after every prompt change.
- **Quality is gated, not hoped for:** one `check` command (format, lint, strict types, complexity, layer contract, dead code, coverage, security lint, dependency audit) runs locally, in pre-commit and in CI. Don't weaken thresholds or add unjustified suppressions.
- **Verify before claiming done:** run the full gate and the CSV validator, and show the output.

## Privacy, security and challenge rules (non-negotiable)
- Allowed: **only the challenge allow-list models** (Claude Haiku 4.5, gemini-3.5-flash, Gemini 3.5 Flash-Lite, gemini-3.1-flash, Gemini 3.1 Flash-Lite, GPT-4.1 mini, GPT-5 mini); any other model in code zeroes AI engineering. We use `gemini-3.5-flash` (extraction) and `gemini-3.5-flash-lite` (phrasing) through a free Google AI Studio key `GEMINI_API_KEY` (ADR 0007); settings enforce the allow-list. Also allowed: and **local** OCR (Tesseract/PaddleOCR) if it's ever needed. **Prohibited:** invoice or receipt extraction services (Azure prebuilt-invoice, Textract AnalyzeExpense, Mindee…). No cloud OCR either.
- **Every model and service in the code must be listed in the README AI usage section**, and the list must match the code.
- CSVs are produced only by the solution. **Never hand-edit `output/`.**
- Never output or log personal identifiers (names, addresses, CNIC, account, reference, consumer or meter numbers). Trajectory logs store image hashes, not image bytes.
- Secrets live only in `.env` (gitignored). `.env.example` lists every variable with placeholders. Real personal bills go only in `samples/real/` (gitignored).
- App uploads: magic-byte allow-list (png/jpg/jpeg/webp), size and pixel caps, re-encoded before use, not persisted beyond the cache.
- **VAPT target:** 0 Critical/High findings. No login by design; abuse is controlled with rate limits and a spend cap; batch generation is CLI-only or limited to allow-listed folders (never a free-text path); model output is rendered as plain text; users get generic errors (no stack traces).

## Trajectory (required deliverable; capture it as you go)
- AI API prompts: versioned files under `source/prompts/`.
- Runtime LLM history: redacted JSONL per run under `source/trajectory/runs/` (inside source/ so the top level matches guide §8.1: output/, source/, demo/).
- Coding-agent prompts: export this project's Claude Code transcripts into `source/trajectory/coding-agent/` before submitting.

## Conventions
- Docs live in `docs/` under the numbered phase folders. ADRs go in `docs/02-architecture/adr/NNNN-title.md`.
- Commit messages use Conventional Commits (`feat:`, `fix:`, `test:`, `docs:`, `chore:`).
- Stack, and the run/test/build commands: **TBD after `/architect`.** Update this file when they're decided.
