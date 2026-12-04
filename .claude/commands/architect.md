---
description: Phase 3. Design the solution architecture (batch pipeline + app on one core) with ADRs
argument-hint: [optional constraints, e.g. preferred stack or hosting]
---
Act as a Claude-certified solutions architect. Use the `senior-architect`, `architecture-designer`, `architecture-patterns`, `software-architecture`, `architecture-decision-records`, `claude-api`, `prompt-engineer`, `level1-extraction`, `level2-answering`, `challenge-submission`, `appsec-vapt` and `code-quality-gates` skills.

Inputs: @docs/01-requirements/requirements.md and @docs/04-qa/edge-cases.md
Constraints from the user: $ARGUMENTS

Steps:
1. Restate the architecturally significant drivers: exact-value extraction scoring, no invented values, numerically correct answers, a **batch CLI and an app sharing one core**, reproducibility from the README (pinned deps), disclosure that matches the code, a trajectory log, and a 2.5-day solo build.
2. Compare 2–3 stacks on: solo time-to-build, image handling, CSV and number tooling, UI speed, testability and hosting. Candidates should include **Python (Streamlit or FastAPI) + Anthropic SDK** and **TypeScript (Next.js) + Anthropic SDK**. Recommend one. If the choice changes which stack skills are useful, say so (we'll swap skills).
3. Model strategy: check current model IDs and pricing with `claude-api` (never from memory). Pick the vision model for extraction (accuracy first: it's the scored part) and a cheaper one for phrasing answers. Use structured outputs / tool use, temperature 0, a retry policy, and a cost estimate for the 10-bill run plus re-runs.
4. Write `docs/02-architecture/architecture.md`:
   - Context and container diagrams (Mermaid).
   - Clean layers: **domain** (BillEvidence, Level1Bill, normalisers, classifiers, validators, Level 2 calculators, all pure) → **application** (ExtractBill, AnswerQuestion, GenerateSubmission use cases) → **ports** (VisionExtractorPort, AnswerPhraserPort, EvidenceCachePort, TrajectoryLogPort, ClockPort) → **adapters** (Claude client, image preprocessing, file cache, CSV writer, UI, CLI).
   - The pipeline from the `level1-extraction` skill and the calculators-plus-phrasing design from `level2-answering`, including the number-grounding guard and the template fallbacks.
   - The cache keyed by image hash (determinism, cost, the app and CSV agree).
   - Error model: unreadable image, missing key, API errors and timeouts, schema failures → the behaviour in the CLI and in the UI.
   - Repo layout matching the submission (`output/`, `source/`, `demo/`, `trajectory/`).
   - Privacy: what is sent where, logged, cached, redacted.
   - **Security architecture:** write `docs/02-architecture/threat-model.md` (STRIDE, from `appsec-vapt/references/threat-model.md`), and show where each control lives (upload pipeline, rate limiter, batch allow-list, error boundary, header middleware or proxy). Weigh the stack's ability to set security headers and limits in the stack comparison.
   - The test strategy for each layer, plus the golden eval harness.
   - **Quality gates:** the package/folder layout, the enforced layer contract (import-linter or dependency-cruiser), the lint/type/coverage thresholds and the CI workflow, per `code-quality-gates`.
5. ADRs in `docs/02-architecture/adr/` (from `0000-template.md`) for: stack, model choice, evidence-first extraction, calculators vs LLM maths, caching, the interpretation decisions, and the security posture (no auth + rate limits + CLI-only batch).
6. Once the user approves, update the Stack and Commands sections of `CLAUDE.md` and propose the skill swaps for the chosen stack.
