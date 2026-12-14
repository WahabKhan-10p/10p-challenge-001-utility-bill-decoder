# Operation Ninja log entries: Utility Bill Decoder (Challenge 001)

Source of truth for the ai-ninja.10pearls.com logs covering this repo. Every entry is a distinct piece of work done on 4–5 Dec 2026, and every claim can be checked in the repo.

- **Repo:** https://github.com/WahabKhan-10p/10p-challenge-001-utility-bill-decoder (commit `fd9e90c`)
- **Checked on 14 Dec 2026:** `python scripts/check.py` passes all 9 checks. There are 291 tests, overall coverage is 98% and domain coverage is 99%.
- **Already on the site:** 126 logs dated 7 May to 19 Nov 2026. None covers this project, so none of these entries is a duplicate.
- **Time comparison:** these entries leave it blank. Fill it in only with hours you can stand behind; the form says a reviewer may be asked to verify large savings.
- **Before you submit:** read each entry, change anything that isn't how it happened, and attach the evidence link.

Form fields: Work Domain · Problem Statement · What did you do · AI tool used · Improvement Types · Outcome · Impact · Time comparison.

---

## 1. Phase-gated AI delivery workflow (CLAUDE.md and 12 slash commands)

- **Work Domain:** Engineering
- **Problem Statement:** I had 3 days to build and submit a scored AI app alone. Without a structure, an AI coding agent jumps straight to code, skips requirements and edge cases, and the result is hard to check or reproduce.
- **What did you do:** I used Claude Code to set up a phase-gated workflow:
  1. A project CLAUDE.md with the scoring contract, engineering principles, privacy rules and a 12-phase table. Each phase writes a document, and the next phase starts only when I approve it.
  2. 12 slash commands in `.claude/commands/` that run one phase each: /requirements, /edge-cases, /golden, /architect, /design-ux, /plan, /build, /qa, /review, /quality-gate, /security-audit and /submit-check.
  3. A priority rule (valid CSVs first, then accuracy, then the app), so the agent always worked on whatever put the most score at risk.
- **AI tool used:** Claude Code
- **Improvement Types:** Process improvement, Automation, Quality
- **Outcome:** Requirements, architecture, ADRs, plan, build and submission each went through a review gate before the next step. The commands are plain markdown and reusable for any future challenge or small project.
- **Impact:** Individual (reusable by the team)
- **Evidence:** `CLAUDE.md`, `.claude/commands/*.md`, `docs/` phase folders

## 2. Domain-knowledge skills for Pakistani electricity bills

- **Work Domain:** Engineering
- **Problem Statement:** Reading K-Electric, LESCO and IESCO bills accurately needs domain knowledge the model doesn't have reliably: layouts, Urdu labels, "CR" meaning a credit (a negative amount), two-digit years, summary versus itemised charges, and grey-boxed personal data. Re-explaining this in every prompt or session is slow and inconsistent.
- **What did you do:** I used Claude Code to write 3 project skills that the agent loads whenever it reads a bill or handles scoring:
  1. `pk-bill-domain` (70 lines): layouts, glossary and traps for each provider.
  2. `level1-extraction` (60 lines): the exact 18-field JSON contract, the evidence-first pipeline, validation and evaluation.
  3. `level2-answering` (46 lines): the 12 fixed questions, which maths is done in code, the grounding guard and the rubric.
- **AI tool used:** Claude Code
- **Improvement Types:** Quality, Knowledge sharing
- **Outcome:** Every session started with the same domain rules, so interpretation decisions such as LESCO's Current Bill excluding FPA and readings on time-of-use bills were applied the same way in code, prompts and README.
- **Impact:** Project Wide
- **Evidence:** `.claude/skills/pk-bill-domain/`, `level1-extraction/`, `level2-answering/`

## 3. Enforced quality and security standard as agent skills and a one-command gate

- **Work Domain:** Engineering
- **Problem Statement:** AI-written code drifts: rising complexity, layer violations, untested branches, insecure upload handling. Reviewing that by eye under deadline pressure doesn't scale.
- **What did you do:** I used Claude Code to:
  1. Write the `code-quality-gates` skill (68 lines), which sets thresholds for complexity (at most 10), strict types, layer contracts, dead code and coverage (at least 85% overall and 95% domain).
  2. Write the `appsec-vapt` skill (55 lines), which covers the threat model, OWASP Top 10 and LLM Top 10 controls, upload hardening and abuse limits.
  3. Build `scripts/check.py`, one command running 9 checks: ruff format, ruff lint, mypy --strict, import-linter, vulture, bandit, pytest with coverage, domain coverage and pip-audit.
  4. Run the same gate in GitHub Actions on every push and pull request, plus a second job that validates the committed CSVs.
- **AI tool used:** Claude Code
- **Improvement Types:** Quality, Automation
- **Outcome:** All 9 checks pass: 291 tests, 98% overall coverage, 99% domain coverage, no known dependency vulnerabilities. The agent had to pass the gate before any task counted as done.
- **Impact:** Project Wide (reusable gate script)
- **Evidence:** `.claude/skills/code-quality-gates/`, `.claude/skills/appsec-vapt/`, `source/scripts/check.py`, `.github/workflows/ci.yml`

## 4. Requirements, architecture, 7 ADRs and threat model

- **Work Domain:** Engineering
- **Problem Statement:** The 188-line challenge brief had to become testable requirements and a design that keeps the LLM out of the scored maths and supports two front doors (CLI and app) without duplicated logic.
- **What did you do:** I used Claude Code to:
  1. Turn the brief into numbered, traceable requirements (184 lines).
  2. Write an architecture document (126 lines) for a clean architecture: pure domain, then ports, use cases, adapters and entry points.
  3. Record 7 ADRs: stack, model choice, evidence-first extraction, calculators instead of LLM maths, evidence cache, security posture and the allowed-model switch.
  4. Write a threat model and 43 lines of edge cases (tilted photos, Urdu text, grey boxes, CR amounts, missing history rows).
  I reviewed and approved each document before the next phase.
- **AI tool used:** Claude Code
- **Improvement Types:** Quality, Documentation
- **Outcome:** The build plan traced every task to requirement IDs, and import-linter enforces the layer contract in CI.
- **Impact:** Individual
- **Evidence:** `docs/01-requirements/requirements.md`, `docs/02-architecture/architecture.md`, `docs/02-architecture/adr/0001`–`0007`, `docs/02-architecture/threat-model.md`, `docs/04-qa/edge-cases.md`

## 5. Evidence-first bill extraction with Gemini vision (document extraction)

- **Work Domain:** Engineering
- **Problem Statement:** Bills arrive as scans, screenshots and tilted photos, some partly in Urdu, with personal data grey-boxed. Scoring requires an exact 18-field JSON per bill, penalises invented values and rewards a correct null.
- **What did you do:** I built an evidence-first pipeline, with Claude Code writing the code under my direction:
  1. Image preparation: magic-byte check, size and pixel caps, EXIF rotation, re-encoding and a SHA-256 hash.
  2. Gemini 3.5 Flash only transcribes printed strings into a schema-validated `BillEvidence` JSON (`response_json_schema`, high media resolution). Invalid output is retried once.
  3. Pure, unit-tested domain code interprets the strings: amounts like "3,430.24" and "38209CR", dates, two-digit years, charge and tax classification, and projection to the 18-key JSON.
  4. Consistency checks raise warnings and never change a printed value. Anything absent or covered by a grey box is null.
- **AI tool used:** Google Gemini (runtime), Claude Code
- **Improvement Types:** Automation, Quality
- **Outcome:** All 10 test bills (KE, LESCO, IESCO) go from image to the Level 1 CSV in one command, and the validator passes. Hallucinated numbers can't reach the output, because the model never does arithmetic or field mapping.
- **Impact:** Individual
- **Evidence:** `source/src/bill_decoder/domain/` (evidence, project, level1, consistency), `adapters/`, `output/level1.csv`

## 6. Versioned extraction prompts, iterated against real bill failures

- **Work Domain:** Engineering
- **Problem Statement:** The first prompt misread two real layouts: history rows printed over the column header, and LESCO's itemised layout. Changing prompts in place would have mixed cached results from different prompt versions.
- **What did you do:** I used Claude Code to:
  1. Keep prompts as versioned files: `extract_v1` → `extract_v2` (rule for history rows printed over the header) → `extract_v3` (describes the itemised LESCO layout), plus `phrase_v1`.
  2. Include the prompt version and model in the evidence-cache key, so a prompt change re-reads bills and never mixes results.
  3. Log every model call to a JSONL trajectory (model, prompt version, image hash, latency, tokens, outcome), which I used to compare runs. That's 822 lines across 9 runs on 4 Dec.
- **AI tool used:** Google Gemini, Claude Code
- **Improvement Types:** Quality
- **Outcome:** Each prompt change is traceable to a specific layout failure and reproducible from the logs. Version selection is a single setting (`EXTRACTION_PROMPT_VERSION`).
- **Impact:** Individual
- **Evidence:** `source/prompts/extract_v1.md`–`extract_v3.md`, `source/trajectory/runs/*.jsonl`

## 7. Deterministic Level 2 answers with an LLM phrasing guard

- **Work Domain:** Engineering
- **Problem Statement:** 12 questions × 10 bills (120 answers) need correct numbers (averages, trends, seasonal comparisons, late-payment differences, estimates). LLMs make arithmetic slips, and a wrong number in one cell loses points.
- **What did you do:** I used Claude Code to:
  1. Build 12 tested calculators that turn the extracted evidence into Facts.
  2. Have Gemini 3.5 Flash-Lite only reword those Facts in plain English.
  3. Add a grounding guard that rejects any phrasing containing a number not in the Facts.
  4. Fall back to a deterministic template answer, so no CSV cell is ever empty and the numbers are the same with or without the LLM (`--no-phrasing`).
- **AI tool used:** Google Gemini (runtime), Claude Code
- **Improvement Types:** Quality, Automation
- **Outcome:** All 120 Level 2 answers are generated with code-computed numbers, and the calculators have their own unit tests (`test_calculators.py`, `test_calculator_edges.py`).
- **Impact:** Individual
- **Evidence:** `source/src/bill_decoder/domain/calc_*.py`, `domain/grounding.py`, `prompts/phrase_v1.md`, `output/level2.csv`

## 8. Allowed-model compliance: switch to Gemini, enforced in code

- **Work Domain:** Engineering
- **Problem Statement:** The challenge allows only certain models, and any other model in the code zeroes the AI-engineering score. I had no key for the allowed Claude model, so the design had to move to allowed Gemini models without breaking the architecture.
- **What did you do:** I used Claude Code to:
  1. Send a research sub-agent to the official Gemini API docs to confirm the exact model IDs, structured-output parameters, thinking settings and free-tier limits.
  2. Record the decision in ADR 0007.
  3. Make `Settings` reject any model outside the allow-list at start-up, with tests.
  4. Log both the requested model and the model Google actually served, which revealed that 3.5 Flash requests are served by 3.6 Flash.
- **AI tool used:** Claude Code, Google Gemini API
- **Improvement Types:** Quality, Risk reduction
- **Outcome:** Only the provider adapter changed; domain and use cases were untouched thanks to the ports. The README AI usage table matches `settings.py` exactly.
- **Impact:** Individual
- **Evidence:** `docs/02-architecture/adr/0007-gemini-allowed-models.md`, `source/src/bill_decoder/adapters/settings.py`, `source/trajectory/coding-agent/agent-a8726a338cbfb0285.md`

## 9. Offline, reproducible runs: evidence cache and redacted trajectory

- **Work Domain:** Engineering
- **Problem Statement:** The Gemini free tier allows about 20 requests a day, so judges and I needed to reproduce the outputs without an API key and without spending quota, while logs must never hold images or personal identifiers.
- **What did you do:** I used Claude Code to:
  1. Build a file cache of the model's transcription, keyed by image SHA-256, prompt version and model.
  2. Ship the cache, so `generate` reproduces `level1.csv` exactly with no network calls.
  3. Write a JSONL trajectory per run that stores image hashes (never bytes) and redacts API keys and long identifier-like numbers.
  4. Write `export_transcripts.py` to export the redacted coding-agent transcripts for the submission.
- **AI tool used:** Claude Code
- **Improvement Types:** Efficiency, Automation, Quality
- **Outcome:** Warm runs are instant and cost nothing. A cold run on all 10 bills fits in one day's free-tier quota, and the AI trajectory is reviewable without exposing personal data.
- **Impact:** Individual
- **Evidence:** `source/src/bill_decoder/adapters/` (cache, trajectory), `source/cache/evidence/`, `source/scripts/export_transcripts.py`

## 10. Streamlit app on the same core, hardened for abuse

- **Work Domain:** Engineering
- **Problem Statement:** The app had to upload a bill, show the image and Level 1 details, answer questions and generate the CSVs. It also needed to avoid duplicating pipeline logic and be safe to expose: no login, file uploads, model output displayed on screen.
- **What did you do:** I used Claude Code to:
  1. Build the Streamlit app as a thin entry point over the same use cases as the CLI.
  2. Validate uploads with magic bytes, a 10 MB cap, a pixel cap and a decompression-bomb guard, then re-encode them and never write them to disk.
  3. Add per-session limits on reads and questions and a question-length cap.
  4. Restrict batch generation to server-side allow-listed folders, with no free-text path.
  5. Render model output as escaped plain text and show friendly errors with a reference ID instead of stack traces.
- **AI tool used:** Claude Code
- **Improvement Types:** Quality, Security
- **Outcome:** The app and CLI produce the same results from one core. The app and upload handling are covered by tests (`test_web.py`, `test_image_prep.py`), and a demo video was recorded.
- **Impact:** Individual
- **Evidence:** `source/src/bill_decoder/entrypoints/web/`, `source/tests/entrypoints/test_web.py`, `demo/demo.mp4`

## 11. Automated submission packaging and verification

- **Work Domain:** Engineering
- **Problem Statement:** The submission needed an exact top-level layout (output/, source/, demo/), CSVs in template order with no empty cells, no secrets, and an AI usage section that matches the code. Late submissions aren't accepted, so a manual mistake would be costly.
- **What did you do:** I used Claude Code to:
  1. Write a CSV validator (headers, bill IDs and row order match the templates, no empty cells, all 18 JSON keys present) that `generate` runs automatically, with exit codes for partial failure.
  2. Write `scripts/package.py` to build `submission.zip` with the required layout and no `.env`.
  3. Write the README (quick start, offline reproduction, AI usage, security, limitations) and a demo script.
- **AI tool used:** Claude Code
- **Improvement Types:** Automation, Quality
- **Outcome:** A safety-net submission was ready on the first evening, as planned, and repackaging after each fix is a single command.
- **Impact:** Individual
- **Evidence:** `source/scripts/package.py`, `source/src/bill_decoder/application/` (validator), `README.md` in `source/`, `docs/06-submission/demo-script.md`

## 12. Property-based tests for amount parsing and month arithmetic

- **Work Domain:** Engineering
- **Problem Statement:** Bills print amounts in shapes like "3,430.24" and "38209CR", and Level 2 trend answers depend on month arithmetic. Hand-picked examples miss odd values, and a slip in either silently corrupts every downstream number.
- **What did you do:** I used Claude Code, with the `property-based-testing` skill, to add two Hypothesis property tests beside the example tests:
  1. `parse_amount` round-trip: for any 2-decimal value from -1,000,000,000 to 1,000,000,000, printing it comma-formatted (with `CR` for negatives) and parsing it returns the original value.
  2. `YearMonth.shift` reversibility: for years 2000-2090, all 12 months and shifts of -60 to +60, shifting and shifting back returns the same month, and the month index moves by exactly the shift.
- **AI tool used:** Claude Code
- **Improvement Types:** Quality, Testing
- **Outcome:** Both properties pass on the generated inputs, on top of the example tests, and domain coverage is 99%. This is a small piece of work; claim it as such.
- **Impact:** Individual
- **Evidence:** `source/tests/domain/test_amounts.py` (line 37), `source/tests/domain/test_dates.py` (line 64)

## 13. Guard hook: block forbidden writes and non-allowed models before they happen

- **Work Domain:** Engineering
- **Problem Statement:** The project's hardest rules lived only as prose in CLAUDE.md: never hand-edit `output/` (the CSVs must come only from the solution), never touch `.env` or real bills, and use only the challenge's allowed models (any other model zeroes the AI-engineering score). Nothing stopped an agent from breaking them, and I would only notice at the end.
- **What did you do:** I used Claude Code to build a PreToolUse hook (`harness.py guard`) that inspects every Edit, Write and MultiEdit call. It blocks writes to `output/`, `.env` (but allows `.env.example`) and `samples/real/`, and it rejects any model ID in `source/src/` that is not on the 7-model allow-list. It returns the reason to the agent so it can correct itself, and logs the block.
- **AI tool used:** Claude Code
- **Improvement Types:** Automation, Quality, Risk reduction
- **Outcome:** I ran the hook as configured: a write to `output/level1.csv` was blocked (exit 2) with the reason, a `gpt-4o` string in `src/` was blocked, and `.env.example` and an allowed Gemini ID passed. A known limit is documented: a shell redirect from the Bash tool bypasses it, so CI still validates the committed CSVs.
- **Impact:** Project Wide
- **Evidence:** `source/scripts/harness.py` (guard), `.claude/settings.json`

## 14. Post-edit hook: format and lint feedback after every edit, and the bug it exposed

- **Work Domain:** Engineering
- **Problem Statement:** Lint and format errors from AI-written code were only found when the full gate ran at the end, after many more edits had piled on top of them.
- **What did you do:** I used Claude Code to build a PostToolUse hook (`harness.py post-edit`). After each edit to a Python file under `source/` it runs `ruff format` and then `ruff check` on that file and, on failure, returns the errors to the agent immediately. While testing it on its own source file, it reported errors the project config allows in `scripts/` (print and subprocess rules). I traced this to ruff applying per-file ignores only to relative paths, and fixed the hook to pass a path relative to `source/`.
- **AI tool used:** Claude Code
- **Improvement Types:** Automation, Quality, Efficiency
- **Outcome:** After the fix the hook passes on the harness file and flags a real finding in it (`SIM105`), which I then corrected. Lint errors now reach the agent on the edit that introduced them.
- **Impact:** Project Wide
- **Evidence:** `source/scripts/harness.py` (post_edit), `source/trajectory/harness/events.jsonl`

## 15. Stop gate: the agent cannot finish while the fast quality gate is red

- **Work Domain:** Engineering
- **Problem Statement:** An agent can say "done" while format, types, layer contracts or tests are failing. Relying on it to remember to run the gate, or on me to check, is unreliable under deadline pressure.
- **What did you do:** I used Claude Code to build a Stop hook (`harness.py stop`). If code under `source/src`, `tests` or `scripts` differs from git HEAD, it runs a fast gate (format, lint, strict types, import-linter layers, tests with `-x`) and, on the first failure, blocks the stop with the tool output as the reason so the agent keeps working. It skips when nothing changed and when the stop was already retried (loop guard), so it cannot spin forever.
- **AI tool used:** Claude Code
- **Improvement Types:** Automation, Quality
- **Outcome:** I ran it live on the working tree: it passed and logged `stop_gate passed=true`. Tests cover the block, pass, no-change and loop-guard paths.
- **Impact:** Project Wide
- **Evidence:** `source/scripts/harness.py` (stop, code_changed), `source/trajectory/harness/events.jsonl`

## 16. Tests for the harness itself, which caught a path-resolution bug

- **Work Domain:** Engineering
- **Problem Statement:** Hooks that enforce rules are only trustworthy if the enforcement is tested. A guard that silently lets a case through, or a hook that depends on the directory it runs from, is worse than no guard.
- **What did you do:** I used Claude Code to write 29 tests (`tests/scripts/test_harness.py`) covering the protected-path patterns, every allowed model, rejection of unknown models (and allowing them in tests that check rejection), guard blocking and logging, post-edit lint reporting, the stop gate's four paths, bad JSON input and unknown subcommands. The tests failed on a real flaw: relative paths were resolved against the current directory instead of the project root, so a relative `source/src/a.py` was mis-classified. I fixed `relative()` to resolve against the project root.
- **AI tool used:** Claude Code
- **Improvement Types:** Quality, Testing
- **Outcome:** All 29 tests pass, `ruff` and `mypy --strict` are clean on the harness and its tests, and the full 9-check gate still passes.
- **Impact:** Individual
- **Evidence:** `source/tests/scripts/test_harness.py`

## 17. Builder agent with restricted tools, following the TDD rules

- **Work Domain:** Engineering
- **Problem Statement:** When one agent writes code, reviews it and declares it done, nothing separates "written" from "checked". The building role needs clear rules and a defined report.
- **What did you do:** I used Claude Code to define a `tdd-builder` sub-agent (`.claude/agents/tdd-builder.md`). It implements exactly one plan task test-first, stays inside the clean-architecture layers, must not write to protected paths or use non-allowed models, runs the full `check.py` gate before reporting, and reports files changed, tests added and the pasted gate summary (saying so if it is red). Its tools are limited to Read, Grep, Glob, Edit, Write and Bash.
- **AI tool used:** Claude Code
- **Improvement Types:** Process improvement, Quality
- **Outcome:** The agent definition exists and is wired to the guard hook. I have not yet run it on a real plan task, so I am not claiming results from it.
- **Impact:** Individual
- **Evidence:** `.claude/agents/tdd-builder.md`

## 18. Three independent read-only reviewer agents: QA, security and design

- **Work Domain:** Engineering
- **Problem Statement:** A builder reviewing its own diff tends to confirm it. Verification should come from separate roles that did not write the code and cannot edit it.
- **What did you do:** I used Claude Code to define three read-only sub-agents with tools limited to Read, Grep, Glob and Bash: `qa-evaluator` (re-runs tests and the CSV validator, checks edge cases against `docs/04-qa/edge-cases.md`, lists untested cases), `security-auditor` (checks uploads, free-text paths, model output rendering, error leakage, PII in logs, allow-listed models and dependencies against the threat model, with severity and a fix per finding) and `design-reviewer` (checks layer violations, LLM-computed numbers, unversioned prompts and calls that bypass the trajectory log).
- **AI tool used:** Claude Code
- **Improvement Types:** Quality, Process improvement
- **Outcome:** The three agent definitions exist, each told to report only what it ran or read. I have not yet run them on a real change, so I am not claiming findings from them.
- **Impact:** Individual
- **Evidence:** `.claude/agents/qa-evaluator.md`, `.claude/agents/security-auditor.md`, `.claude/agents/design-reviewer.md`

## 19. /factory orchestrator command: build, parallel review, fix loop, gate, run record

- **Work Domain:** Engineering
- **Problem Statement:** The lifecycle had a command per phase but nothing that chained build, independent review and the gate for a single task, or recorded what happened.
- **What did you do:** I used Claude Code to write `/factory <task>`. It frames the task with a definition of done, delegates the build to `tdd-builder`, runs the three reviewers in parallel on the diff (giving them the changed files, not the builder's opinion), sends confirmed defects back to the builder for at most two rounds, runs the full gate itself, and writes a run record to `docs/07-factory/runs/`. It states the human gates: scope approval, no commits unless asked, and a person decides to merge.
- **AI tool used:** Claude Code
- **Improvement Types:** Automation, Process improvement
- **Outcome:** The command is written and registered, and the builder and reviewers it delegates to are defined. It has not yet been run end to end on a task, so I am not claiming run results.
- **Impact:** Individual
- **Evidence:** `.claude/commands/factory.md`, `docs/07-factory/runs/`

## 20. Harness documentation: the loop, what is enforced in code, human gates and limits

- **Work Domain:** Engineering
- **Problem Statement:** A team asking whether anyone has adopted harness engineering or an AI-native software factory needs a clear, honest description of what exists, what is enforced and what is not.
- **What did you do:** I used Claude Code to write `docs/07-factory/harness.md`: the control loop diagram, a table of guides (CLAUDE.md, skills, commands, agents) versus sensors (the three hooks, the full gate, the golden eval), the rules now enforced in code instead of prose, the human gates, and known limits (the guard sees Edit/Write only so a Bash redirect bypasses it, hook paths point at the Windows virtualenv, and same-family reviewers are a backstop to the deterministic gate rather than a replacement).
- **AI tool used:** Claude Code
- **Improvement Types:** Documentation, Knowledge sharing
- **Outcome:** The document matches what is built and tested, including the limits. It can be shared with colleagues or a customer who asks about this approach.
- **Impact:** Project Wide
- **Evidence:** `docs/07-factory/harness.md`

## 21. Independent read-only security audit of the bill decoder by a separate agent

- **Work Domain:** Engineering
- **Problem Statement:** I had built the app with the same agent that would review it, which tends to confirm its own work. The challenge targets 0 Critical/High security findings, and an upload app with no login needs uploads, paths, model output and logs checked by someone who did not write the code.
- **What did you do:** I used Claude Code to run the `security-auditor` agent (read-only: Read, Grep, Glob, Bash) against the whole codebase using the threat model and the appsec-vapt skill.
  1. It ran `bandit -ll` and `pip-audit` from the project virtualenv.
  2. It reviewed upload validation, path handling, model-output rendering, error leakage, secrets, the model allow-list, prompt-injection handling, timeouts and logging of PII.
  3. It reported 7 findings with severity, file and fix: 3 Medium (no global spend cap, requested vs served model naming, committed cache and trajectory with weak PII redaction) and 4 Low.
  4. I checked the findings against the code before acting, and the line numbers it quoted were unreliable, so I re-verified each claim myself.
- **AI tool used:** Claude Code
- **Improvement Types:** Quality, Operational Efficiency
- **Outcome:** 0 Critical and 0 High findings. bandit reported 0 issues and pip-audit found no known vulnerabilities. Two findings I confirmed (Generate button without a limit, free-text questions logged verbatim) were fixed the same day; the rest are recorded as open in the run record.
- **Impact:** Project Wide
- **Evidence:** run record with findings and what I verified, `docs/07-factory/runs/2026-12-14-review-and-fix.md`

## 22. Independent QA pass: requirement-to-test traceability and gap analysis

- **Work Domain:** Engineering
- **Problem Statement:** The test plan was an empty stub, so there was no record of which requirements the 320 tests actually cover, and the scored CSVs depend on edge cases such as credit amounts, missing history and a failed bill in a batch.
- **What did you do:** I used Claude Code to run the `qa-evaluator` agent (read-only). It:
  1. Ran the full suite with coverage and the CSV validator and pasted the real output.
  2. Built a traceability table mapping each requirement ID to named tests, or marking it uncovered.
  3. Checked all 33 documented edge cases against the tests.
  4. Probed the domain code for breakage and reported 10 gaps with file and line.
  I reproduced the two most serious gaps myself before acting on them.
- **AI tool used:** Claude Code
- **Improvement Types:** Quality, Knowledge / Skill Gain
- **Outcome:** 320 tests passed at 97.89% coverage and the validator passed 6 of 6 checks. The pass named the uncovered items (FR-L1-08, FR-L1-09, FR-APP-04, prompt injection) and found two real defects, which were fixed in the same session; the "targeted re-read" for failed consistency checks is still not implemented.
- **Impact:** Project Wide
- **Evidence:** run record `docs/07-factory/runs/2026-12-14-review-and-fix.md`

## 23. Independent architecture and AI-design review

- **Work Domain:** Engineering
- **Problem Statement:** The design rules that protect the score (the LLM never computes a number, the domain layer stays pure, prompts are versioned, every model call is logged) are easy to erode as code grows, and I had no independent check that they still held.
- **What did you do:** I used Claude Code to run the `design-reviewer` agent (read-only). It ran import-linter, mypy, ruff and vulture and traced the code against each rule: layer imports, where every Level 2 number comes from, the grounding guard, prompt loading, trajectory logging and README-vs-code consistency. It ranked 7 findings with the smallest fix for each. I verified the three highest against the code and found its line numbers were wrong in places, so I re-checked every claim.
- **AI tool used:** Claude Code
- **Improvement Types:** Quality
- **Outcome:** 3 import-linter contracts kept and 0 broken, no Critical or High findings, and the LLM-never-computes-a-number rule held. It found a dead duplicate method, a Generate flow duplicated between the CLI and the app, and unflagged sign handling for subsidy lines; I fixed the dead code and left the other two as open items.
- **Impact:** Project Wide
- **Evidence:** run record `docs/07-factory/runs/2026-12-14-review-and-fix.md`

## 24. Fixed a silent credit-to-charge sign bug and a whole-batch crash risk, test-first

- **Work Domain:** Engineering
- **Problem Statement:** Two defects threatened the scored CSVs. A Unicode minus, a trailing minus or a "CR" prefix was parsed as a positive amount, so a credit could silently become a charge with no warning. Separately, one unexpected error while reading a bill or computing an answer would abort the whole batch, losing the CSV pair that is the top priority.
- **What did you do:** I used Claude Code to reproduce both bugs myself, then had the `tdd-builder` agent fix them test-first.
  1. Wrote failing tests, then changed `parse_amount` so U+2212, en and em dashes, a trailing minus and a CR prefix are negative, while `Rs.3,716/-` stays positive.
  2. Wrapped bill reading and answer building so an unexpected error falls back to a null bill or the "unreadable" answer, with the traceback logged and a justified lint suppression.
  3. Added 8 tests: 6 parametrized sign cases and 2 batch-failure tests.
  4. Required the committed CSVs to stay byte-identical.
- **AI tool used:** Claude Code
- **Improvement Types:** Quality, Operational Efficiency
- **Outcome:** The bugs reproduced before the fix (0.53- gave +0.53) and parse correctly after it (-0.53). I confirmed independently that `level1.csv` regenerates byte-identical to the committed file and that `level2.csv` has the same hash from the original and fixed code, so no scored output changed. The full gate passes 9 of 9 with 330 tests.
- **Impact:** Project Wide
- **Evidence:** diff of the fixes and the gate and hash verification output

## 25. Privacy and abuse-limit fixes found by the reviews: question logging, Generate limit, dead code

- **Work Domain:** Engineering
- **Problem Statement:** The reviews found three problems against the project's own rules. Free-text questions typed into the app were written verbatim to the trajectory log, which is a submitted deliverable and could contain a name or address. The Generate button, unlike reads and questions, had no per-session limit, so one visitor could trigger up to 10 vision calls repeatedly. And a duplicate `cache_namespace` existed that nothing used.
- **What did you do:** I used Claude Code to verify each finding in the code, then had the `tdd-builder` agent fix them test-first.
  1. The phrasing trajectory now records `question_sha256` and `question_len` instead of the text, with a test that asserts the text is not present.
  2. Added `MAX_GENERATES_PER_SESSION = 3` using the existing limit helper, with a Streamlit AppTest.
  3. Removed the unused `cache_namespace` from the port and the Gemini adapter, and replaced its test with one on the real `extraction_namespace`.
- **AI tool used:** Claude Code
- **Improvement Types:** Quality, Cost Reduction
- **Outcome:** Typed questions no longer reach the logs, Generate is capped at 3 per session, and the dead code is gone. The gate passes 9 of 9 with 330 tests and 97.9% coverage. A global spend cap is still open, because the session limit resets on page refresh.
- **Impact:** Project Wide
- **Evidence:** diff of the fixes and the gate and hash verification output

## 26. First end-to-end run of the agent factory: parallel review, triage, build, independent verification

- **Work Domain:** Engineering
- **Problem Statement:** The harness, the specialist agents and `/factory` had only been written, not run, so I had no proof that the loop of independent review, fix and verification actually works or catches problems an author would miss.
- **What did you do:** I used Claude Code as the orchestrator to run the loop on the finished bill decoder.
  1. Ran three read-only reviewer agents in parallel (security, QA, design).
  2. Triaged their reports myself: I reproduced or read the code for each important finding and discarded line numbers that turned out to be wrong.
  3. Sent five confirmed defects to the `tdd-builder` agent with a hard rule that the scored CSVs stay byte-identical.
  4. Re-ran the full gate myself and proved the CSV hashes against the original code in a git worktree.
  5. Wrote the run record, including what was left open.
  During step 3 the project's own stop-gate hook blocked the session because the builder's in-progress edits had three lint errors, and they were fixed before the final gate.
- **AI tool used:** Claude Code
- **Improvement Types:** Productivity, Quality
- **Outcome:** The loop found and fixed 5 real defects in one session, using three reviewer agents and one builder, ending with the gate at 9 of 9 and 330 tests. It also showed the limits: reviewers' line numbers were wrong, so every finding needed verification.
- **Impact:** Project Wide
- **Evidence:** run record `docs/07-factory/runs/2026-12-14-review-and-fix.md`, harness events log
