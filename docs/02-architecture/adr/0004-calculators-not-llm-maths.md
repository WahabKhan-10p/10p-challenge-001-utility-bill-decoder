# 0004. Level 2 numbers come from code calculators; the LLM only phrases

- Status: Accepted
- Date: 2026-12-04

## Context
Level 2 checks the numbers: averages, differences, percentages and estimates.

## Decision
Each of Q1–Q12 has a pure calculator (decision log D-10…D-22) that returns `Facts` (the numbers, the method, caveats and a deterministic template answer). The phrasing model sees only the Facts. A guard extracts every number from the phrased text; any number not derivable from the Facts rejects the text (one regeneration, then the template).

## Consequences
Answers are numerically correct by construction. The phrasing adds readability, not risk. The CLI can run fully offline for Level 2 (`--no-phrasing`).
