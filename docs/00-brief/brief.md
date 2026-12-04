# Challenge brief: Challenge 001, Utility Bill Decoder

> Source: `Challenge - 001/AI App Challenge — Participant Guide.docx`, transcribed 2026-12-04. If this file and the guide ever differ, **the guide wins**.
> Data: `Challenge - 001/train/bills/` (5 bills, no answers), `Challenge - 001/test/bills/` (10 scored bills), `Challenge - 001/test/csv/level1.csv` and `level2.csv` (templates).

## 1. The challenge
Over one weekend, build an AI app that reads an electricity bill, pulls out its details and explains them in plain language.

- **Input:** a K-Electric (KE), LESCO or IESCO bill as a scanned image, screenshot or photo (`.png` / `.jpg`). Some bills are tilted, some are partly in Urdu, and names, addresses and ID numbers are covered with grey boxes.
- **Three required parts:**

| Part | Task | Output |
|---|---|---|
| Level 1: Extraction | Extract non-identifying billing details, readings, charges, taxes, payable amounts | One JSON object per bill in `level1.csv` |
| Level 2: Explanation and questions | Answer customer questions using the bill; some need calculations or estimates | One text answer per bill and question in `level2.csv` |
| The app | UI: upload a bill, see the extracted details, ask questions | A working UI (section 7) |

The solution generates both CSV files by running on the test bills. **The app uses the same extraction and answering logic.**

## 2. Schedule
- Opens Fri 04/12/2026. **Deadline Sun 06/12/2026, 11:59 PM PKT.** No late submissions.
- Portal: app-challenge.10pearls.com/submit. You can resubmit; only the latest submission is scored.

## 3. Allowed tools and AI rules
- Any LLM from any provider, at your own cost.
- AI coding assistants are allowed. List them in the README's AI usage section.
- **Local OCR** (Tesseract, PaddleOCR) is allowed.
- **Prohibited:** ready-made invoice or receipt extraction services (Azure prebuilt-invoice, Textract AnalyzeExpense, Mindee and similar).
- **Disclosure:** list every model and service in README.md. The list must match the code.
- **Generated results only:** code must produce both CSVs. Hand-edited results are rejected, and the organisers may re-run the solution.
- Individual work, one submission per person.

## 4. Data
- `train/bills/`: IESCO_0004.jpg, KESC_0004.png, KESC_0008.png, LESCO_0005.png, LESCO_0006.png. No answers are provided.
- `test/bills/`: 10 bills (IESCO_0002/3/5, KESC_0002/3/5/6, LESCO_0001/2/8).
- `bill_id` = the file name without its extension. **K-Electric files use `KESC`, but the JSON `provider` value is `KE`.**
- `level1.csv`: `bill_id,json`, 10 rows, json empty.
- `level2.csv`: `bill_id,question_id,question,answer`, 120 rows (the same 12 questions × 10 bills), answer empty.

## 5. Level 1: Extract bill details
Every field is always present, even when null.

```json
{
  "provider": "KE | LESCO | IESCO",
  "tariff": "string",
  "sanctioned_load_kw": "number",
  "bill_month": "YYYY-MM",
  "reading_date": "YYYY-MM-DD",
  "issue_date": "YYYY-MM-DD",
  "due_date": "YYYY-MM-DD",
  "previous_reading": "number",
  "current_reading": "number",
  "units_consumed": "number",
  "charges": [ { "type": "energy | fixed | fpa | quarterly_adjustment | surcharge | meter_rent | subsidy | other", "amount": "number" } ],
  "total_charges": "number",
  "taxes": [ { "type": "gst | electricity_duty | income_tax | municipal_tax | other_tax", "amount": "number" } ],
  "total_taxes": "number",
  "current_bill": "number",
  "arrears": "number",
  "payable_within_due_date": "number",
  "payable_after_due_date": "number"
}
```

### 5.2 General rules
- Extract values **as printed**. Don't recalculate, round or correct bill amounts.
- Amounts are numbers in PKR with labels and commas removed: `Rs. 19,964` → `19964`.
- Credits and subsidies are negative: `38209CR` → `-38209`.
- Dates: `22nd Sep 2026` → `2026-09-22`; `MAR 2026` → `2026-03`.
- `null` when a value isn't printed, is blank, is under a grey box or is unreadable. **A correct null scores as correct. Don't guess.** Use `[]` for an empty list.
- Exclude personal identifiers: no names, addresses, CNIC, or account, reference, consumer or meter numbers.

### 5.3 Field rules
| Field | Return |
|---|---|
| provider | KE, LESCO or IESCO |
| tariff | Tariff code exactly as printed (e.g. `A1-R`, `A-1a(01)`) |
| sanctioned_load_kw | Labelled Sanc Load / S.Load / San Load |
| bill_month | YYYY-MM |
| reading_date, issue_date, due_date | YYYY-MM-DD. Due date = the last date to pay without a late surcharge |
| previous_reading, current_reading | Printed meter readings |
| units_consumed | Units billed this month, as printed |
| charges | One entry per line in the charges section. Skip blank lines and lines printed as 0. Keep separate entries when a type repeats |
| total_charges | Printed charges subtotal, else null |
| taxes | One entry per line in the tax/government section. **Classify a line by its section, not its name.** If only a combined tax amount is printed, return `[]` and put the amount in total_taxes |
| total_taxes | Printed tax subtotal, else null |
| current_bill | Printed amount for this month's bill |
| arrears | Previous dues carried forward, printed sign kept; null if blank |
| payable_within_due_date | Amount payable by the due date |
| payable_after_due_date | Amount payable after the due date; **if several, the highest** |

### 5.4 Types
Charges: `energy` (cost of units: Variable Upto … Units, Cost of Electricity, Energy Charges) · `fixed` · `fpa` (FPA and FCA) · `quarterly_adjustment` (QTA, Uniform Quarterly Adjustment) · `surcharge` (Additional Surcharge (PHL), F.C Surcharge) · `meter_rent` (meter/service rent) · `subsidy` (government subsidy/relief, negative) · `other`.
Taxes: `gst` (sales tax/GST, incl. GST on FPA) · `electricity_duty` (ED) · `income_tax` · `municipal_tax` (municipal/local charges under taxes, e.g. KE MUCT (KMC)) · `other_tax` (extra tax, further tax, TV fee…).

### 5.5 CSV encoding
Each JSON on a single line inside a quoted cell, with inner quotes doubled:
`KESC_0008,"{""provider"":""KE"",""tariff"":""A1-R"",""sanctioned_load_kw"":3, ... }"`

## 6. Level 2: Answer user questions
Answer 12 questions per test bill (120 answers) in plain English, **using only information on the bill**.

### 6.1 Answer rules
- **Get the numbers right.** Averages, differences, counts, percentages and estimates are checked. Using code for calculations is recommended.
- **Ground in the bill.** No outside tariff or rate data. If a needed value isn't shown, say so.
- **Label estimates** and explain how they were calculated.
- **Explain ambiguity:** state the interpretation used, or answer both.
- No personal identifiers. Answer in English even if the bill is partly in Urdu.

### 6.2 The 12 test questions (identical for every bill)
| ID | Question |
|---|---|
| Q1 | Is this a net-metered (solar) connection or a standard connection? How did you tell? |
| Q2 | Which month in the last 12 months had the highest units consumed? |
| Q3 | How much fuel adjustment am I being charged (shown as FPA or FCA on the bill), and for which month? |
| Q4 | If I don't pay on time, what late payment surcharges will be added? |
| Q5 | Am I consuming more units than in the same month last year? |
| Q6 | What are my average monthly units consumed, and how does this month compare? |
| Q7 | How many more units do I consume in summer (June-August) than in winter (December-February)? |
| Q8 | Looking at the payments for the 12 months shown on the bill, have I been paying every bill? |
| Q9 | Have my units consumed gone up or down over the last 3 months? |
| Q10 | Based on the 12 months trend, how many units should I expect to consume next month? |
| Q11 | If I wanted to spread my electricity cost evenly across the year, how much should I set aside each month? |
| Q12 | If I consume the same units as last month, what would my bill be roughly? |

### 6.3 Sample answers (training bill KESC_0008)
- *How much of my bill is taxes?* "Taxes and duties total PKR 569.62 out of your current bill of PKR 3,430.24, or about 16.6%. The bill shows a split of 83.39% energy charges and 16.61% taxes. The tax lines are sales tax (PKR 520.21), electricity duty (PKR 29.41) and MUCT (KMC) (PKR 20.00)."
- *How many months in my history went above 200 units?* "Two of the 12 previous months exceeded 200 units: July 2025 (239) and August 2025 (203). The current month used 151 units, so the count is two whether or not the current month is included."

## 7. The app
**Required:**
1. Upload a bill and show the image on screen.
2. Show the Level 1 fields in a readable layout: summary amounts, dates, readings, and charge and tax tables.
3. Ask questions: the user types a question and gets a Level 2-style answer.
4. Generate results: run on a folder of bills to produce level1.csv and level2.csv (a command or a button).
5. Handle errors clearly: unreadable image, missing API key, model error.

Any framework (Streamlit, Gradio, React, Next.js, Flask…). "A clear, usable UI is expected, but polish doesn't make up for wrong numbers."

**Stretch (optional):** plain-English (or Urdu) explanation of each line item · chart of the consumption history · compare two bills side by side · mobile-friendly view · public deployment linked in the README.

## 8. What to submit
A public GitHub repo (the last commit on the default branch before the deadline) or a ZIP (no node_modules, venvs, build output or .env).

```
your-submission/
├── output/
│   ├── level1.csv     10 rows: bill_id, json
│   └── level2.csv     120 rows: bill_id, question_id, question, answer
├── source/
│   ├── README.md      setup, run commands, AI usage
│   ├── .env.example   every env var, API keys as placeholders
│   └── …              app and solution code
└── demo/              optional, encouraged
    └── demo.mp4       ≤ 3 minutes
```

**CSV rules:** generated from the templates by the solution · original column names and row order · don't change bill_id, question_id or question · UTF-8 · quote cells with commas, quotes or line breaks using a CSV library · one-line JSON with doubled quotes · **no empty json or answer cells**.

**README.md:** runtime version; dependencies with exact versions (requirements.txt `pkg==x.y.z` or package.json + package-lock.json); exact commands to start the app; exact commands to generate both CSVs from a folder of bills; **AI usage section** (models, APIs and services used by the solution, plus the AI tools used to write the code; write "none" for an unused category); key design decisions and known limitations.

**.env.example:** every variable the code reads, with real non-secret values (provider, model name) and placeholders for keys. Example: `MODEL_PROVIDER=anthropic`, `MODEL_NAME=claude-haiku-4-5`, `API_KEY=your-api-key-here`.

**LLM trajectory:** provide the LLM interaction history (trajectory), the AI API prompts, and the coding-agent prompts used during development.

**Demo video (≤ 3 min, optional):** start the app → upload a bill with the image visible → its Level 1 details → answers to a few questions → generate both CSVs for the test bills.

## 9. Assessment
| Area | What is looked at |
|---|---|
| Extraction accuracy | Correct Level 1 fields across the test bills. **Missing fields and invented values count against you** |
| Answer quality | Correct, specific, grounded Level 2 answers, accurate numbers, clear statements when information isn't available |
| The app | Working, usable, covers section 7 |
| Engineering quality | Clean, well-organised code with graceful error handling |
| AI design | Thoughtful, reliable use of AI, with the model used where it adds the most value |
| Completeness and reproducibility | Someone else can set it up and run it from the README |

### Final checklist (from the guide)
- [ ] Both CSVs generated by the solution, valid, with no empty cells
- [ ] level1.csv has 10 rows and level2.csv has 120, in the original order
- [ ] App starts from the README commands and covers the required flow
- [ ] README has setup, run and AI usage sections
- [ ] .env.example included; no real keys, secrets or .env
- [ ] LLM trajectory, AI API prompts and coding-agent prompts included
- [ ] Repo is public (or the ZIP has been opened and checked)
- [ ] Demo plays and is ≤ 3 min (if included)
- [ ] Submitted before Sun 11:59 PM PKT
