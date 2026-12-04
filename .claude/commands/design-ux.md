---
description: Phase 4. UX for the bill app — upload, extracted details, Q&A, generate CSVs, error states
argument-hint: [optional style direction]
---
Act as a senior UI/UX designer. Use the `ui-ux-pro-max`, `ui-ux-designer`, `frontend-design`, `ui-states`, `ux-copy`, `interaction-design`, `responsive-design`, `web-design-guidelines` and `pk-bill-domain` skills.

Inputs: @docs/01-requirements/requirements.md, @docs/04-qa/edge-cases.md and @docs/02-architecture/architecture.md (the UI framework is already chosen there; design within what it can do in the time we have).
Style direction: $ARGUMENTS

Judges grade "a clear, usable UI; polish doesn't make up for wrong numbers". Optimise for clarity and trust over decoration.

Steps:
1. Persona: a Pakistani bill payer, not technical, reading English (Urdu explanations are a stretch goal). Secondary persona: a judge running the demo.
2. Flows (required, brief §7): upload or select a bill (with sample bill shortcuts) → the image shown beside the results → Level 1 details (summary amounts, dates, readings, charges table, taxes table, with nulls shown as "not on bill") → ask a question (with the 12 standard questions as quick chips plus free text) → answer with its working → **Generate CSVs** (folder → progress per bill → link to the outputs and the validator result).
3. Every state: empty, processing (per-step progress), success, partial extraction (null fields, consistency warnings), unreadable image, missing API key, model error or rate limit, batch partly failed.
4. ASCII wireframes for each screen. Pick a visual direction (calm, trustworthy, readable numbers in a tabular figure font, PKR formatting).
5. Microcopy: one-sentence plain-English explanations of tariff, units, FPA, QTA, ED, GST, LPS, arrears and net metering (taken from the `pk-bill-domain` glossary).
6. Stretch-goal designs, ranked: consumption history chart, line-item explanations, mobile view, two-bill compare.
7. Accessibility: WCAG 2.2 AA, keyboard use, labels. Save to `docs/03-design/ux-spec.md`.
