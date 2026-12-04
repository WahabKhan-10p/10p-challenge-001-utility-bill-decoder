# Master specification: Challenge 001, Utility Bill Decoder

| | |
|---|---|
| Status | **Approved** 2026-12-04 (the user said "start building"; D-02 and D-10…D-22 accepted as proposed) |
| Source | `Challenge - 001/AI App Challenge — Participant Guide.docx` → [brief](../00-brief/brief.md). §-numbers below refer to the guide |
| Scope rule | **Build exactly what the guide requires, at the highest quality. Nothing else.** Anything not traceable to a guide section or an assessment area is out of scope (§9 of this spec) |
| Deadline | Sun 06/12/2026 23:59 PKT. Safety-net submission Sat night |

---

## 1. Goal and how we win
Produce a solution that, given KE/LESCO/IESCO bill images, generates `level1.csv` and `level2.csv` and serves the same logic through a simple app. We win on the six assessed areas (§9 of the guide). Each one maps to requirements here:

| Assessment area (guide §9) | What maximises it | Requirements |
|---|---|---|
| Extraction accuracy: missing fields **and invented values** count against us | Transcribe exactly; null when unsure; deterministic normalisation; consistency checks; eval on the golden set | FR-L1-*, NFR-ACC-* |
| Answer quality: correct numbers, grounded, says when info is missing | Calculators in code; LLM only phrases; number-grounding guard; explicit interpretations | FR-L2-*, NFR-ACC-* |
| The app: works, usable, covers §7 | The 5 required capabilities, clear states, nothing else | FR-APP-* |
| Engineering quality: clean, organised, graceful errors | Clean architecture, enforced quality gate, typed errors | NFR-ENG-* |
| AI design: model used where it adds the most value | The model reads images and writes prose; code does parsing, classification and maths | FR-L1-02, FR-L2-02, NFR-AI-* |
| Completeness and reproducibility | Exact README commands, pinned deps, .env.example, cached evidence, trajectory | FR-SUB-* |

## 2. Users
- **Bill payer** (app user): uploads a bill, wants the key figures and plain-English answers. Non-technical.
- **Judge** (primary evaluator): runs the README commands, re-runs the solution, opens the app, reads the code and the CSVs.

## 3. Inputs and outputs (contract)
**Inputs:** bill images `.png`/`.jpg` named `<bill_id>.<ext>`; `bill_id` prefix `KESC`→provider `KE`, `LESCO`, `IESCO`. Template CSVs `level1.csv` (`bill_id,json`, 10 rows) and `level2.csv` (`bill_id,question_id,question,answer`, 120 rows).
**Outputs:** `output/level1.csv`, `output/level2.csv` written from the templates by the solution (guide §8.2).

## 4. Functional requirements

### 4.1 Batch solution (generates the scored files)
| ID | Requirement (EARS) | Pri | Acceptance criteria |
|---|---|---|---|
| FR-BAT-01 | When the user runs the generate command with a bills folder and a templates folder, the solution shall write `output/level1.csv` and `output/level2.csv`. | Must | One documented command; exit code 0; both files exist |
| FR-BAT-02 | The solution shall preserve the template header, row count, row order and the exact `bill_id`, `question_id` and `question` values. | Must | Validator: byte-equal key columns; 10 and 120 rows |
| FR-BAT-03 | The solution shall never leave a `json` or `answer` cell empty. | Must | Validator passes even when a bill fails (see FR-ERR-03) |
| FR-BAT-04 | The solution shall write each Level 1 JSON on one line, with UTF-8 encoding and quoting done by a CSV library. | Must | Re-parsing the CSV yields JSON identical to the in-memory object |
| FR-BAT-05 | The solution shall run a built-in validator after writing and report pass/fail per check. | Must | The validator output is printed at the end of each run |
| FR-BAT-06 | Where a bill's evidence is already cached for the same image hash, prompt version and model, the solution shall reuse it instead of calling the model. | Must | A second run makes 0 extraction calls and produces identical CSVs |
| FR-BAT-07 | The solution shall process bills concurrently up to a configurable limit. | Should | Concurrency setting in config; default ≤ 4 |

### 4.2 Level 1 extraction (guide §5)
| ID | Requirement | Pri | Acceptance criteria |
|---|---|---|---|
| FR-L1-01 | The solution shall output, per bill, a JSON object with exactly the 18 keys of guide §5.1, in that order, with JSON numbers for numeric fields. | Must | Schema validation passes for all 10 test bills |
| FR-L1-02 | The vision model shall **transcribe printed text** into a structured evidence record (raw strings, section label, confidence); code shall convert it to Level 1 values. | Must | No numeric parsing or arithmetic is done by the model (code review plus prompt) |
| FR-L1-03 | Amount parsing shall remove currency labels and thousands separators, keep the printed decimals, and turn a `CR` suffix or a printed minus into a negative number. | Must | Unit and property tests: `Rs. 19,964`→19964, `38209CR`→-38209, `-0.53`→-0.53, `3,430.24`→3430.24 |
| FR-L1-04 | Date parsing shall output `YYYY-MM-DD` (and `YYYY-MM` for bill_month), handling the formats seen: `07-Apr-2026`, `03-Apr-26`, `21st Apr 2026`, `17 JUL 26`, `Apr-26`, `JUL 2026`, `SEP 26`. 2-digit years map to 20YY. | Must | Unit tests for every listed format |
| FR-L1-05 | When a value is not printed, is blank, is covered by a grey box or is unreadable, the field shall be `null` (lists `[]`). | Must | Golden set: 0 invented values |
| FR-L1-06 | `provider` shall be KE, LESCO or IESCO, confirmed from the bill and consistent with the file prefix. | Must | All 15 bills correct |
| FR-L1-07 | `tariff` shall be the tariff **code** exactly as printed (e.g. `A1-R`, `A-1A(01)`, `A-2a(04)`), never the category text (Domestic/Commercial). | Must | Golden set |
| FR-L1-08 | `sanctioned_load_kw` shall come from Sanc Load / S.Load / San Load, never Conn Load. | Must | Golden set |
| FR-L1-09 | `due_date` shall be the last date to pay without a late surcharge. | Must | Golden set |
| FR-L1-10 | `charges[]` shall have one entry per non-zero, non-blank line in the charges section, with repeated types kept separate (e.g. the two QTA lines in KESC_0004), each classified per guide §5.4. | Must | Golden set multiset match |
| FR-L1-11 | `taxes[]` shall have one entry per line in the tax/government section, classified **by section, not name**. If only a combined tax amount is printed, `taxes=[]` and `total_taxes` = that amount. | Must | LESCO_0006 → `[]`, 1723.51 |
| FR-L1-12 | Subsidy and relief lines shall be negative even when printed unsigned (guide §5.2). | Must | IESCO_0004 subsidy → -3332 (see D-01) |
| FR-L1-13 | `total_charges` / `total_taxes` shall be the **printed** subtotals, or null if none is printed. They're never computed. | Must | Golden set |
| FR-L1-14 | `arrears` shall keep its printed sign; null if blank. | Must | KESC_0008 -0.53; KESC_0004 -91877.02 |
| FR-L1-15 | `payable_after_due_date` shall be the **highest** late amount printed. | Must | KESC_0008 3716; LESCO_0001 9245 |
| FR-L1-16 | The output shall contain no personal identifiers (names, addresses, CNIC, account, reference, consumer or meter numbers). | Must | No extra keys; PII-pattern check on all string values |
| FR-L1-17 | The solution shall run consistency checks (readings vs units, Σlines vs subtotals, charges + taxes vs current bill, payable-after ≥ payable-within, date order) and, on failure, make **one** targeted re-read of the disputed fields. It shall never overwrite a confident printed value with a computed one. | Must | Unit tests for each check; the re-read is logged |

### 4.3 Level 2 answers (guide §6)
| ID | Requirement | Pri | Acceptance criteria |
|---|---|---|---|
| FR-L2-01 | The solution shall answer all 12 questions for every test bill in plain English, from bill content only. | Must | 120 non-empty answers |
| FR-L2-02 | Every number in an answer shall come from a code calculator over the extracted evidence. The LLM only phrases answers from a **Facts** object. | Must | Each Qn has a unit-tested calculator |
| FR-L2-03 | A grounding guard shall reject any answer containing a number not present in (or directly formatted from) its Facts; it regenerates once, then falls back to a deterministic template. | Must | Unit test with an injected wrong number |
| FR-L2-04 | Estimates shall be labelled "estimate" and state the method. | Must | Q10, Q11, Q12 (and Q7 when partial) contain "estimate" and the method |
| FR-L2-05 | When required data isn't on the bill, the answer shall say so and shall not guess. | Must | E.g. KE payment history beyond 3 months |
| FR-L2-06 | When a question is ambiguous, the answer shall state the interpretation used, or give both when they differ. | Must | Per the decisions in §6 |
| FR-L2-07 | Answers shall be in English, with no personal identifiers, month names spelled out ("July 2025") and amounts always with 2 decimals as "PKR 1,234.56" / "PKR 20.00" (guide §6.2 samples). | Must | Style tests |
| FR-L2-08 | Each answer shall lead with the direct answer, then the evidence, then any caveat, in 1–4 sentences. | Should | Rubric review |
| FR-L2-Q1…Q12 | The calculators are specified in §6 (D-10…D-21). | Must | Golden answers for the 5 training bills |

### 4.4 The app (guide §7.1, required items only)
| ID | Requirement | Pri | Acceptance criteria |
|---|---|---|---|
| FR-APP-01 | The app shall let the user select or upload a bill image and display it. | Must | PNG/JPG shown on screen |
| FR-APP-02 | The app shall show the Level 1 fields in a readable layout: summary amounts, dates, readings, a charges table and a taxes table; null fields are shown as "Not shown on bill". | Must | All 18 fields visible |
| FR-APP-03 | The app shall let the user type a question and return a Level 2-style answer, using the same answering logic (the 12 standard intents plus a grounded general path). | Must | E2E: typed question → answer |
| FR-APP-04 | The app shall offer a "Generate results" action (or document the CLI command) that runs the batch on the test folder and reports the validator result. | Must | Produces the same CSVs as FR-BAT-01 |
| FR-APP-05 | The app and the CLI shall call the same application use cases; no extraction or answering logic lives in the UI. | Must | Architecture contract test |

### 4.5 Error handling (guide §7.1 "handle errors clearly")
| ID | Requirement | Pri | Acceptance criteria |
|---|---|---|---|
| FR-ERR-01 | If the API key is missing or invalid, the app and the CLI shall show a clear message ("API key missing: set GEMINI_API_KEY in .env") and exit or disable the actions. They shall show no stack trace and never echo the key. | Must | E2E and CLI test |
| FR-ERR-02 | If an image is unreadable, unsupported or not a bill, the app shall say so plainly. | Must | Tests with a corrupt file, a non-image and a 1×1 image |
| FR-ERR-03 | If the model fails (timeout, rate limit, 5xx, schema-invalid output after one retry), the batch shall continue with the other bills, write a schema-valid all-null JSON and "could not read" answers for the failed bill, and report it. | Must | Fault-injection test; validator still passes |
| FR-ERR-04 | Users shall see friendly messages; technical details go to logs with a correlation ID. | Must | Review |

### 4.6 Submission (guide §8)
| ID | Requirement | Pri | Acceptance criteria |
|---|---|---|---|
| FR-SUB-01 | The repo shall follow the required structure: `output/`, `source/` (README, .env.example, code), `demo/` (optional). | Must | Tree check |
| FR-SUB-02 | The README shall contain: runtime version, exact pinned dependencies, setup steps, the exact app start command, the exact CSV generation command, an AI usage section (solution models/APIs/services; coding tools; "none" where unused) **matching the code**, key design decisions, and known limitations. | Must | `/submit-check` |
| FR-SUB-03 | `.env.example` shall list every env var the code reads, with real non-secret values and placeholder keys. | Must | grep of env reads ⊆ .env.example |
| FR-SUB-04 | The repo shall include the LLM trajectory: the versioned AI API prompts, redacted runtime interaction logs, and the exported coding-agent prompts and transcripts. | Must | `source/trajectory/` present; secret scan clean |
| FR-SUB-05 | A demo video ≤ 3 min shall show the 5 steps of guide §8.6. | Should | Optional per the guide, but encouraged and cheap |

## 5. Field-level reference (KESC_0008, our reading of the image; the guide shows only `provider`, `tariff`, `sanctioned_load_kw`)
`provider` KE · `tariff` A1-R · `sanctioned_load_kw` 3 · `bill_month` 2026-04 · `reading_date` 2026-04-03 · `issue_date` 2026-04-07 · `due_date` 2026-04-21 · `previous_reading` 8819 · `current_reading` 8970 · `units_consumed` 151 · `charges` fixed 900, energy 1054, energy 663.51, quarterly_adjustment 52.91, fpa 125.27, surcharge 64.93 · `total_charges` 2860.62 · `taxes` electricity_duty 29.41, gst 520.21, municipal_tax 20 · `total_taxes` 569.62 · `current_bill` 3430.24 · `arrears` -0.53 · `payable_within_due_date` 3430 · `payable_after_due_date` 3716.
(Not given by the guide: §5.5 shows only the first three keys. To be confirmed against the image in `/golden`. Note that "Amount Payable within Due Date" is printed rounded (3,430) and must not be "fixed" to 3430.24.)

## 6. Decision log (interpretations: defaults proposed, ⚠ = needs your confirmation)
**Level 1**
| ID | Question | Decision | Rationale |
|---|---|---|---|
| D-01 | Subsidy printed unsigned (PITC "Subsidies 566") | Emit negative (-566) | Guide §5.2/§5.4 say subsidies are negative |
| ⚠ D-02 | LESCO/IESCO front pages print only a **summary** breakdown (Total Electricity Charges, Subsidies, Net Electricity Charges, Taxes, Current Bill; right column: Arrears, Installment, Adjustments, W.E Credit, Lock Open Credit, Total FPA) | `total_charges` = Total Electricity Charges; `charges` = the individual non-zero component lines only: Subsidies → `subsidy` (negative), Total FPA → `fpa`, any non-zero Installment/Adjustment/Credit line → `other`. Net Electricity Charges, Taxes and Current Bill are subtotals mapped to their own fields, not charge lines. `taxes=[]`, `total_taxes` = Taxes | Literal reading of "one entry per line in the charges section" without double-counting subtotals. **Highest-risk interpretation on the test set (6 of 10 bills are PITC).** The mapping is isolated in one function so it can flip in minutes |
| D-03 | Multiple meter rows (net metering: KESC_0004, LESCO_0005) | `previous_reading`/`current_reading` = null unless exactly one row is the billed meter; `units_consumed` = the single headline/billed units if printed (KE "901 units"), else null | "Don't guess"; a correct null scores |
| D-04 | KE Net Metering Benefit / "Outstanding Balance" lines below the current-month total | Not charges (printed after "Electricity Charges for current month"); they inform Q1 only | Section rule |
| D-05 | Arrears printed with a suffix ("39411 / 2") | The numeric amount (39411), confirmed by Grand Total = Current Bill + Arrears | Consistency check |
| D-06 | Garbled date labels ("Till 01--CT") | Don't parse the label; `payable_after_due_date` uses the highest amount; a date that can't be read is null | Don't guess |
| D-07 | Payable within a credit bill (CR, "NOT TO BE PAID") | The printed value with its sign (54770CR → -54770) | Guide §5.2 |

**Level 2** (the history window and the calculators)
| ID | Question | Decision |
|---|---|---|
| D-10 | "Last 12 months" | The **12 months before the bill month** as printed in the history (KE: the 12 bars before the current one; PITC: the 12 table rows). The current month (`units_consumed`) is reported separately and used where the question implies it. Every answer states which months it used |
| D-11 Q1 | Net-metered? | Yes if any of these is printed: "NET METERING", Customer Type NM, a Net Metering Benefit line, import/export meter rows, negative history units. The answer cites the evidence. Otherwise "standard", citing the single meter and the absence of export lines |
| D-12 Q2 | Highest month | argmax over the window; list ties; mention whether the current month would beat it |
| D-13 Q3 | Fuel adjustment | Sum of `fpa` amounts and the reference month from the line label ("FCA :Apr-26") or the Urdu note (translated). If the month isn't printed, say so |
| D-14 Q4 | Late surcharges | Each printed LPS amount and its date window; the payable-after amounts; extra = highest after − within. If all are 0 or it's a credit bill, say none applies |
| D-15 Q5 | Same month last year | `units_consumed` vs the history value for bill_month − 12 months; difference and %; if absent, say so |
| D-16 Q6 | Average | Mean of the 12-month window (1 dp); this month's difference and %; also the mean including the current month if it changes the conclusion |
| D-17 Q7 | Summer vs winter | Jun–Aug vs Dec–Feb **within the window**: totals and the per-month average difference; list the months found; label it partial if any are missing |
| D-18 Q8 | Paying every bill? | PITC: per month, payment ≥ bill (allowing for rounding) = paid; list unpaid/partial months; blank payment = not shown. KE: only the months printed (3); say the rest isn't shown |
| D-19 Q9 | Last 3 months trend | The most recent 3 months ending with the current bill month (two history months + current); direction with values; also mention the previous-3 view if it differs |
| D-20 Q10 | Next month estimate | **Estimate** = the same calendar month last year (from the window) × the ratio (this month ÷ same month last year), clamped to 0.5–2.0; fall back to the 12-month average if inputs are missing. State the method and also give the plain 12-month average |
| D-21 Q11 | Monthly set-aside | Mean of the printed **billed amounts** over the window (PITC). KE (3 printed bills): **estimate** = average monthly units × this bill's effective rate (current_bill ÷ units), plus the average of the bills shown. Net-metered or credit months are explained |
| D-22 Q12 | Same units as last month | **Estimate** = last month's units × this bill's effective rate (current_bill ÷ units_consumed); note that slab and fixed charges make it approximate; also quote last month's printed bill if shown |

⚠ Only D-02 needs your call. If the challenge site/FAQ clarifies summary breakdowns, follow it. Every other decision follows directly from the guide's rules.

## 7. Non-functional requirements
| ID | Category | Requirement | Measure |
|---|---|---|---|
| NFR-ACC-01 | Accuracy | Level 1 field accuracy on the golden set | ≥ 95% of scalar fields exact; charges/taxes multiset F1 ≥ 0.9 |
| NFR-ACC-02 | Accuracy | Invented values (non-null where truth is null) | **0** on the golden set |
| NFR-ACC-03 | Accuracy | Level 2 numeric correctness on the golden answers | 100% of calculator outputs match the hand-computed values |
| NFR-AI-01 | AI design | Model use limited to image transcription and answer phrasing; temperature 0; structured output; versioned prompts | Review |
| NFR-AI-02 | AI design | Strongest available vision model for extraction (the scored part); a cheaper model for phrasing. IDs checked against current docs | ADR |
| NFR-PERF-01 | Performance | Cold batch run of 10 bills (extraction + 120 answers) | ≤ 5 min; warm (cached) ≤ 30 s |
| NFR-PERF-02 | Performance | App: upload → details | ≤ 60 s cold, ≤ 2 s cached; question → answer ≤ 10 s |
| NFR-COST-01 | Cost | Cost per full cold run measured from token usage and reported in the README | Recorded |
| NFR-REP-01 | Reproducibility | Fresh clone → README → app and CSVs work; pinned deps; the same CSVs on re-run (cache) | `/submit-check` |
| NFR-ENG-01 | Engineering | Clean architecture with an enforced layer contract; quality gate green (format, lint, strict types, complexity ≤ 10, coverage ≥ 85% overall and ≥ 95% domain) | `/quality-gate` |
| NFR-ENG-02 | Engineering | A typed error hierarchy translated at the boundaries; no swallowed errors | Review |
| NFR-PRIV-01 | Privacy | No PII in outputs, logs or trajectory; logs hold image hashes, not image bytes | Log grep test |

### Security (proportionate to a locally-run app with no accounts and no public deployment)
| ID | Requirement | Measure |
|---|---|---|
| SEC-01 | Uploads: magic-byte allow-list (png/jpg/jpeg/webp), ≤ 10 MB, pixel cap, decode and re-encode before use, in memory | Upload abuse tests pass |
| SEC-02 | Batch generation from the app is limited to server-side allow-listed folders; no free-text paths | Traversal tests pass |
| SEC-03 | Bill text and questions are treated as untrusted data; outputs are schema-bound; answers rendered as plain text | Prompt-injection set passes |
| SEC-04 | The API key only comes from the env, server-side; never logged or echoed | gitleaks clean; error tests |
| SEC-05 | Bounded consumption: `max_tokens` and timeouts on every call; ≤ 2 retries; question length ≤ 500 chars | Tests |
| SEC-06 | Dependencies pinned; SCA shows 0 High/Critical; SAST shows 0 High | `/security-audit` |

## 8. MVP order (each step is shippable)
1. **Batch slice:** evidence extraction → Level 1 → template answers → both CSVs valid. Submit as a safety net.
2. Extraction accuracy loop on the golden set (prompt + normalisers + D-02 mapping).
3. The 12 calculators + phrasing + grounding guard.
4. The app (FR-APP-01…05) on the same core, with the error states.
5. README, .env.example, trajectory, demo, `/security-audit`, `/submit-check`, resubmit.

## 9. Out of scope (deliberately not built)
- **All §7.2 stretch goals:** line-item explanations, Urdu output, consumption chart, two-bill comparison, mobile-specific layout, public deployment.
- Accounts, login, a database, persistent storage of bills, history across sessions.
- PDF input, multi-page or back-page bills, providers other than KE/LESCO/IESCO.
- Cloud OCR and invoice-extraction services (prohibited); local OCR unless the eval proves it's needed.
- Any outside tariff data in answers.
- Features not listed in §4.

## 10. Open items for approval
1. ⚠ **D-02:** summary-breakdown mapping for LESCO/IESCO (it affects 6 of the 10 test bills).
2. Approve the Level 2 interpretations D-10…D-22.
3. Approve the out-of-scope list (§9), which confirms that no stretch goals are built.
