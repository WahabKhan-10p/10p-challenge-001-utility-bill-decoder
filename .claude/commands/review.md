---
description: Phase 8. Architecture, correctness, AI-design, security and UX review of the current code
argument-hint: [optional path or area]
---
Review $ARGUMENTS (or the whole solution if empty) using the `code-reviewer`, `clean-code`, `improve-codebase-architecture`, `secure-code-guardian`, `sharp-edges`, `level1-extraction`, `level2-answering`, `web-design-guidelines` and `ux-audit` skills.

Check:
1. Layer violations against `docs/02-architecture/architecture.md`; the app and the CLI share one core (no duplicated logic).
2. Correctness: parsing (amounts, CR, dates), classification, calculators, CSV writing; unhandled errors; any path that could write an empty cell.
3. AI design: model output validated, maths not done by the LLM, the grounding guard present, prompts versioned, trajectory logged, the README AI usage matches the actual imports and model IDs.
4. Security and privacy: secrets, upload validation (type, size), PII in logs or outputs, prompt injection from bill text.
5. Clean code: naming, function size, duplication, dead code. Reproducibility: pinned versions.
6. UX: missing states, copy, accessibility.
Report findings ranked by **score impact**, with `file:line` and a suggested fix. Don't change code until the user picks which findings to fix.
