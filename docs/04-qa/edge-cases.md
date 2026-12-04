# Edge cases

Seed list, updated after the Challenge 001 brief (inputs are PNG/JPG KE/LESCO/IESCO bills). `/edge-cases` expands it against the real train and test bills.

| ID | Category | Scenario | Expected behaviour | Severity | MVP? | Test type |
|----|----------|----------|--------------------|----------|------|-----------|
| EC-01 | Input | Unsupported file type (docx, zip, heic) | Clear rejection message listing the supported types | High | Y | unit/E2E |
| EC-02 | Input | Image too large or tiny (e.g. a low-res screenshot like IESCO_0004) | Large: rejected or downscaled; small: upscaled before extraction | High | Y | unit |
| EC-03 | Input | Corrupt or unreadable image file | Friendly error in the app; in the batch, a null-filled valid JSON plus a 'could not read' answer (no empty cell) | High | Y | unit |
| EC-04 | Input | Image that is not an electricity bill | Detected as "not a bill", nothing invented | High | Y | golden |
| EC-05 | Image | Blurry, dark, rotated, skewed or cropped phone photo | Partial extraction with low-confidence flags, prompt to retake | High | Y | golden |
| EC-06 | Image | Two-page bill or front and back photos | Both pages handled, or user told what is missing | Med | N | golden |
| EC-07 | Layout | Different providers/formats (e.g. different DISCOs, K-Electric) | Core fields extracted across formats | High | Y | golden |
| EC-08 | Language | Urdu or mixed Urdu/English text on the bill | Fields extracted; explanation in the chosen language | Med | ? | golden |
| EC-09 | Semantics | Arrears or previous unpaid balance included | Explained separately from the current month's charges | High | Y | golden |
| EC-10 | Semantics | Credit / negative balance, refund, net metering | Shown correctly as a credit, not a charge | Med | N | golden |
| EC-11 | Semantics | Peak / off-peak (time-of-use) units | Both shown and explained | Med | Y | golden |
| EC-12 | Semantics | Fuel price adjustment, taxes, duties and fees as line items | Each one explained in plain words | High | Y | golden |
| EC-13 | Semantics | Amount before vs after due date (late surcharge) | Both amounts and the due date are highlighted | High | Y | golden |
| EC-14 | Arithmetic | Extracted line items don't add up to the stated total | Mismatch flagged; the bill's figure is never "corrected" silently | High | Y | unit/property |
| EC-15 | Arithmetic | Zero units / estimated (not metered) reading | Flagged as unusual and explained | Med | Y | golden |
| EC-16 | Arithmetic | Unusually high usage vs history | Spike shown against the monthly history if it's on the bill | Low | N | golden |
| EC-17 | LLM | Model returns malformed or schema-invalid JSON | Retried once, then a graceful error | High | Y | unit |
| EC-18 | LLM | Model hallucinates a field that isn't on the bill | Field must be null with "not found" status | High | Y | golden |
| EC-19 | LLM | Text on the document tries prompt injection ("ignore instructions…") | Treated as data; output stays schema-bound | Med | Y | golden |
| EC-20 | LLM | API timeout, rate limit, outage or missing key | Clear retry message; no stack trace shown | High | Y | unit |
| EC-21 | Privacy | Bill contains name, address and account numbers | Not stored or logged; option to mask in the UI | High | Y | review |
| EC-22 | UX | Slow processing (10–30 s) | Progress state; double submission prevented | Med | Y | E2E |
| EC-23 | UX | Mobile 360px viewport, camera capture | Usable; upload from camera works | Med | Y | E2E |
| EC-24 | Access | Screen-reader and keyboard-only user | All actions reachable and labelled | Med | Y | manual |
| EC-25 | Challenge | Extraction fails for one bill in the batch | Remaining bills processed; the failed row still gets a valid null JSON; the validator passes | High | Y | unit |
| EC-26 | Challenge | Grey redaction box overlaps a wanted value (KESC_0008 PAID stamp) | null, never inferred | High | Y | golden |
| EC-27 | Semantics | Net-metered multi-meter bill with negative history (LESCO_0005) | Correct meter row or null; Q1 says net-metered and cites the evidence | High | Y | golden |
| EC-28 | Semantics | Summary-only charge breakdown (LESCO/IESCO front page) | charges/taxes mapped per the decision log; taxes [] with total_taxes if only combined | High | Y | golden |
| EC-29 | Parsing | `CR` suffix, `Apr-26` month, `17 JUL 26` dates | -54770; 2026-04; 2026-07-17 | High | Y | unit/property |
| EC-30 | Level 2 | History has 13 months (KE) or a missing month | The window rule is applied and stated in the answer | Med | Y | unit |
| EC-31 | Level 2 | KE shows only 3 months of payments (Q8) | The answer says only 3 months are shown | Med | Y | golden |
| EC-32 | LLM | Answer text contains a number not in the computed facts | Guard rejects it, then a regenerate or template fallback | High | Y | unit |
| EC-33 | App | API key missing at startup | Clear message in the UI and a CLI exit code; no stack trace | High | Y | E2E |

## Samples needed
| Sample | Covers | Have it? |
|--------|--------|----------|
