---
name: level2-answering
description: How to answer the 12 fixed Challenge 001 customer questions (and free-form app questions) from extracted bill evidence — deterministic calculators per question, grounding/estimate/ambiguity rules, answer templates, and grading rubric. Use when designing, prompting, coding, testing or reviewing Level 2 answers or level2.csv.
---

# Level 2 answering

Source of truth: `docs/00-brief/brief.md` §6. Inputs come from `BillEvidence` (see `level1-extraction`), never from a second free-form read of the image.

## Architecture: compute in code, phrase with the LLM
```
BillEvidence ─► normalise history → [(YYYY-MM, units, bill?, payment?, status?)]
            ─► calculator(Qn) → Facts {values, method, caveats, missing[]}   (pure functions, unit-tested)
            ─► phrasing (LLM or template) gets ONLY the Facts → answer text
            ─► guard: every number in the answer must appear in Facts (regex check); else regenerate or fall back to the template
```
- The 12 CSV questions are fixed, so **each gets a dedicated calculator**. Free-form app questions go to a router: match one of the 12 intents, or run a general "answer from the Facts sheet only" prompt that has the full normalised bill and may say "the bill doesn't show that".
- A deterministic **template fallback** exists for every Qn, so a model outage still produces a non-empty CSV cell (empty cells are disqualifying).

## Calculators (the spec; settle the edge rules in /requirements)
| Q | Needs | Computation | Caveats to state |
|---|---|---|---|
| Q1 net-metered? | net_metering_signals, meter rows, negative units/CR | Net-metered if an explicit "NET METERING" label, an export/import meter pair, or negative history units are present; else standard | Say **which evidence** was used |
| Q2 highest month | history (last 12) | argmax units; list ties | Whether the current month is included; KE has 13 bars |
| Q3 fuel adjustment | fpa lines, fpa reference month | Sum of fpa amounts; month from the "FCA :Feb-26" text or the Urdu note | If the month isn't printed, say so |
| Q4 late surcharges | LPS tiers, payable within/after | Each tier: amount and date window; extra = after − within | Use printed amounts only; mention the % if printed |
| Q5 vs same month last year | history | units(bill_month) vs units(bill_month − 12) | If that month isn't in the history, say so |
| Q6 average | history | mean of the 12 months (state whether the current month is included); difference and % vs the current month | Show the formula; net-metered negatives |
| Q7 summer vs winter | history | Σ or mean of Jun–Aug vs Dec–Feb **present in the window**; state which months were found | Missing months → partial, labelled |
| Q8 paying every bill? | payments history | Count months with payment ≥ bill (or paid > 0); list the gaps | KE shows only 3 months; say "only N months shown" |
| Q9 last 3 months trend | history | Compare the last 3 months in order (up/down/mixed) with values | Define "last 3" (including the current month?) and state it |
| Q10 next month estimate | history | **Estimate**: e.g. the same month last year, adjusted by the YoY ratio of recent months, or a 3-month average. Pick one method, document it, label it "estimate" | Must say "estimate" and how it was calculated |
| Q11 even monthly set-aside | history bills (PKR) | mean of the billed amounts over the months shown | Credits/negatives; months without a bill amount |
| Q12 same units as last month | current bill, units, last month's units and bill | **Estimate** using this bill's effective rate (current_bill / units) × last month's units, or last month's printed bill | No outside tariffs; label it an estimate; slab caveat |

All maths in code, using `Decimal` (or equivalent) for money. Round **only for display** (PKR to 2 dp or whole numbers, as the bill does; percentages to 1 dp).

## Answer style (graded)
- 1–4 sentences, plain English, specific numbers with units (PKR, units), month names spelled out ("July 2025").
- The direct answer first, then the evidence, then the caveat. Example from the brief: "Two of the 12 previous months exceeded 200 units: July 2025 (239) and August 2025 (203). The current month used 151 units, so the count is two whether or not the current month is included."
- Ambiguity: state the interpretation used, or give both when they differ.
- Missing data: "The bill doesn't show X, so I can't …". Never guess.
- No PII, no outside tariff knowledge, English only.

## Rubric for eval (`llm-evaluation`)
Score each answer 0–2 on: numeric correctness (versus a calculator run on the golden evidence), groundedness (every number traceable to the Facts), handling of missing data and ambiguity, estimate labelling, clarity. Golden answers for the 5 training bills live in `samples/expected/<bill_id>.level2.json`.
