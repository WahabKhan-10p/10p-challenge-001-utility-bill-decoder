# Build plan

Ordered by score at risk. Checkpoints: **Fri night** M0 + M1 code done · **Sat midday** M2 golden eval ≥ target · **Sat night** safety-net submission · **Sun evening** final.

| ID | Task | Test first | Done when | Traces |
|---|---|---|---|---|
| **M0** | Scaffold: `source/` package, pinned deps, settings, quality gate (`scripts/check.py`), CI, pre-commit | Gate runs on the empty package | `python scripts/check.py` green | NFR-ENG-01 |
| M1.1 | Domain parsers: `parse_amount`, `parse_date`, `parse_month` | Examples from FR-L1-03/04 + property tests | 100% branch coverage | FR-L1-03/04, EC-29 |
| M1.2 | `BillEvidence` schema + classifier + projection to Level1Bill (itemised KE, summary PITC per D-02) | Fixture evidence for KESC_0008 → brief worked example | Worked example matches exactly | FR-L1-01,05–16 |
| M1.3 | Consistency checks → warnings | One test per check | Values are never altered | FR-L1-17 |
| M1.4 | History normaliser + Q1–Q12 calculators + templates + grounding guard | KESC_0008 hand-computed values | Every calculator tested, incl. missing data | FR-L2-*, D-10…D-22 |
| M1.5 | Ports + use cases: ExtractBill, AnswerQuestion, GenerateSubmission (partial failure → null JSON + "could not read") | Fake extractor incl. failing one | Validator passes with a failed bill | FR-BAT-*, FR-ERR-03 |
| M1.6 | Adapters: image prep, cache, Gemini vision, Gemini phraser (ADR 0007), CSV templates, trajectory, settings | Corrupt/tiny/huge images; cache round-trip; stub client | Live run on 1 bill works | SEC-01, FR-BAT-06 |
| M1.7 | CLI `bill-decoder generate` + validator report | CLI test with fake extractor | Both CSVs valid; exit codes | FR-BAT-01…05 |
| **M1 ✔** | Run on the 10 test bills, commit `output/` → **safety-net submission** | | Validator green | |
| M2 | Golden set for the 5 train bills (user-verified), `scripts/eval_golden.py`, prompt iterations, targeted re-read | Scorer tests | ≥ 95% scalar, 0 invented | NFR-ACC-01/02 |
| M3 | Phrasing quality: rubric review of 120 answers; tune templates and phrasing prompt | Guard tests | Rubric pass | FR-L2-07/08 |
| M4 | Streamlit app: upload → image → Level 1 → Q&A → generate (allow-listed) + error states | Use-case tests; E2E smoke | All §7.1 items demoed | FR-APP-*, FR-ERR-* |
| M4b | Security hardening + `/security-audit` | Abuse tests | 0 High | SEC-* |
| M5 | README, AI usage, `.env.example`, trajectory export, demo, `/submit-check` | | Checklist green | FR-SUB-* |
| — | *Cut line: stretch goals (§7.2) not built* | | | |

**Risks and fallbacks:** API key unavailable → everything except extraction runs and is tested with fixtures; poor photo → nulls rather than guesses; API outage → cache + template answers; cost → cache, ~$1 per cold run.
