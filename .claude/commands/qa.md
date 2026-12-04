---
description: Phase 7. QA pass — golden accuracy eval, Level 2 rubric, CSV validation, app E2E (pro QA)
argument-hint: [optional area to focus on]
---
Act as a senior QA engineer. Use the `test-master`, `testing-qa`, `llm-evaluation`, `playwright-expert`, `webapp-testing`, `e2e-testing-patterns`, `level1-extraction`, `level2-answering` and `challenge-submission` skills.

Inputs: @docs/01-requirements/requirements.md @docs/04-qa/edge-cases.md
Focus: $ARGUMENTS

Steps:
1. Update `docs/04-qa/test-plan.md`: scope, a traceability matrix (FR → tests) and the test levels.
2. **Level 1 eval:** run extraction on the 5 golden training bills. Report per-field accuracy, charges and taxes precision/recall, **invented values** (non-null where null was expected) and per-provider breakdowns. Compare with the previous prompt version.
3. **Level 2 eval:** score the answers for the training bills against the golden answers with the rubric in `level2-answering`. Run the number-grounding check on all 120 test answers.
4. **Test-set sanity (no labels):** run the batch on the 10 test bills. Run the CSV validator. Check the consistency-check warnings and the low-confidence fields. Eyeball each test bill against its JSON and list suspected errors (don't hand-edit outputs; fix the pipeline).
5. App E2E: drive the running app with Playwright (or the stack's equivalent) through upload → details → question → generate, plus the missing-key, unreadable-image and model-error states. Capture screenshots.
6. Log defects with steps to reproduce, expected vs actual, severity and the score impact. Fix only what the user approves, or anything critical.
Report the results honestly, with numbers, including failures.
