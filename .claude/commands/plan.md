---
description: Phase 5. Turn approved docs into a time-boxed, test-first build plan to the Sunday deadline
argument-hint: [optional hours available]
---
Use the `writing-plans`, `challenge-submission` and `code-quality-gates` skills.

Inputs: @docs/01-requirements/requirements.md @docs/02-architecture/architecture.md @docs/03-design/ux-spec.md @docs/04-qa/edge-cases.md
Hours available: $ARGUMENTS

Write `docs/05-plan/plan.md` with milestones ordered by **score at risk**:
- M0 scaffold: repo layout, pinned deps, env loading, trajectory logger, CSV validator, test runner, gitleaks pre-commit hook, the full `code-quality-gates` setup (formatter, linter, strict types, complexity limits, layer contract, coverage thresholds, SAST/SCA) wired into one `check` script, and the GitHub Actions CI. The gate must be green on the empty scaffold before M1.
- M1 **end-to-end batch slice**: one bill → evidence → Level 1 JSON → level1.csv row, plus template answers → level2.csv. Every cell is non-empty and the validator passes. Submit this early as a safety net.
- M2 extraction accuracy: normalisers, classifiers, validators, golden eval loop, prompt iterations (record the score per version).
- M3 Level 2: the 12 calculators (TDD), phrasing with the grounding guard, eval against the golden answers.
- M4 app: upload, display, Q&A and generate, on the same core, with all error states.
- M4b security hardening: upload pipeline, rate limits and spend cap, headers, error boundary, then `/security-audit` and fixes.
- M5 README, AI usage, .env.example, trajectory export, demo video, `/submit-check`, resubmit.
- Below the cut line: the stretch goals.

For each task: ID, files touched, the test to write first, a definition of done, and its FR and EC IDs. Time-box each task and set checkpoints (Fri night, Sat midday, **Sat night submission**, Sun evening final). Note risks and fallbacks (poor photo, API outage, cost). Ask the user to approve before building.
