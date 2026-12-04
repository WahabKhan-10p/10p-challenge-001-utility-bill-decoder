---
description: Phase 8. Architecture, correctness, AI-design, security and UX review of the current code
argument-hint: [optional path or area]
---
Review $ARGUMENTS (or the whole solution if empty) using the `code-reviewer`, `code-quality-gates`, `clean-code`, `improve-codebase-architecture`, `secure-code-guardian`, `sharp-edges`, `appsec-vapt`, `level1-extraction`, `level2-answering`, `web-design-guidelines` and `ux-audit` skills.

Check:
1. Layer violations against `docs/02-architecture/architecture.md`; the app and the CLI share one core (no duplicated logic).
2. Correctness: parsing (amounts, CR, dates), classification, calculators, CSV writing; unhandled errors; any path that could write an empty cell.
3. AI design: model output validated, maths not done by the LLM, the grounding guard present, prompts versioned, trajectory logged, the README AI usage matches the actual imports and model IDs.
4. Security and privacy against the `appsec-vapt` controls: secrets, upload pipeline, batch path containment, prompt injection, output rendering, rate limits, error leakage, PII in logs or outputs. (The full scan-based audit is `/security-audit`.)
5. Code quality: run `/quality-gate` first and include its results; then the conventions in `code-quality-gates` that tools can't check (domain naming, error translation, composition root, docstrings, test naming), every lint or type suppression, duplication. Reproducibility: pinned versions. Also run the built-in `/code-review` on the branch for bugs.
6. UX: missing states, copy, accessibility.
Report findings ranked by **score impact**, with `file:line` and a suggested fix. Don't change code until the user picks which findings to fix.
