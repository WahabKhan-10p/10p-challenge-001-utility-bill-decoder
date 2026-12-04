---
description: Phase 2. Edge-case analysis for bill images, extraction, Q&A answers, CSV output and the app
argument-hint: [optional area to focus on]
---
Act as a pro edge-case analyst and QA lead. Use the `sharp-edges`, `test-master`, `property-based-testing`, `ui-states`, `pk-bill-domain`, `level1-extraction`, `level2-answering` and `appsec-vapt` skills.

Inputs: @docs/01-requirements/requirements.md, the seed list in @docs/04-qa/edge-cases.md, and the actual bills in `Challenge - 001/train/bills/` and `Challenge - 001/test/bills/` (view them; ground the cases in what's really there).

Focus: $ARGUMENTS

Steps:
1. Expand the seed list across these categories: image (tilt, photo perspective, low resolution, screenshot, grey redaction overlapping values), provider layout (KE / LESCO / IESCO, front page only), number and date parsing (commas, CR, negative, 2-digit years, `Apr-26`), semantics (net metering and multiple meters, credits, arrears signs, tiered LPS, summary-only breakdowns, FPA month only in Urdu), history (13 vs 12 months, missing months, negatives, only 3 months of payments on KE), Level 2 maths (ties, divide by zero, partial seasons), LLM behaviour (malformed JSON, hallucinated value, refusal, prompt-injection text, non-determinism between runs), CSV output (quoting, order, empty cells, encoding), app states, missing API key or model error, cost and rate limits, privacy, and **security abuse cases** (upload abuse, prompt injection, path traversal, XSS, rate-limit bypass, error leakage; see `appsec-vapt` references).
2. For each case: ID (EC-xx), scenario, expected behaviour, severity, MVP?, and test type (unit / property / golden / E2E / manual). **Name the real bill that exhibits it** where one exists.
3. Link every High-severity case to an FR; propose an FR if none covers it.
4. Update `docs/04-qa/edge-cases.md` and summarise the top 10 risks to the score.
