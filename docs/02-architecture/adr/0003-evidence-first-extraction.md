# 0003. Evidence-first extraction: the model transcribes, code interprets

- Status: Accepted
- Date: 2026-12-04

## Context
Scoring rewards exact printed values and correct nulls, and punishes invented ones. LLMs are good readers and unreliable formatters and calculators.

## Decision
The vision call returns `BillEvidence`: raw printed strings (amounts like "38209CR", dates like "Apr-26"), the section each line sits in, the summary breakdown lines, history rows, late-payment tiers and net-metering signals. Code then parses amounts and dates, classifies lines by section and label, applies the decision log (D-01…D-07), and projects to the 18-key Level 1 JSON. One call per bill feeds both levels.

## Consequences
- Parsers and the projection are pure and unit-tested; interpretation changes (e.g. D-02) are code edits, not prompt edits, and don't need a re-extraction.
- The schema must be rich enough for Level 2 (history, payments, LPS tiers).
