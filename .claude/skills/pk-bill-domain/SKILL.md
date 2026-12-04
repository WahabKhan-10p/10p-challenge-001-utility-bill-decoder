---
name: pk-bill-domain
description: Domain knowledge of Pakistani electricity bills (K-Electric/KE, LESCO, IESCO): layouts, terms (FPA/FCA, QTA, PHL, ED, GST, MUCT, LPS, net metering, CR), where each Level 1 field and the 12-month history appear per provider, and known traps. Use whenever reading a bill image, writing extraction prompts, labelling golden data, or answering bill questions.
---

# Pakistani electricity bills: domain guide

Verified against the training bills in `Challenge - 001/train/bills/`. When a new bill contradicts this guide, update this file (and `references/provider-layouts.md`) instead of special-casing the code silently.

## Glossary (also used for plain-English explanations)
| Term on bill | Meaning | Level 1 mapping |
|---|---|---|
| Units / kWh | Energy used this month (current − previous reading × MF) | `units_consumed` |
| MF | Meter multiplying factor (usually 1) | not extracted |
| MDI | Maximum demand indicator (kW) | not extracted |
| Sanc/San Load, S.Load | Sanctioned (contracted) load in kW | `sanctioned_load_kw` |
| Conn Load | Connected load. **Not** sanctioned load | not extracted |
| Tariff (A1-R, A-1a(01), A-1b(03)T …) | Tariff code. Copy **exactly** as printed. "Tariff Category: Domestic" is not the code | `tariff` |
| Protected / Unprotected | Domestic slab status (protected = lower rates). Text, not a number | context only |
| Variable Upto N Units / Cost of Electricity / Energy Charges | Energy cost slabs | `charges[].type=energy`, one entry per slab line |
| Fixed Charges | Fixed monthly charge | `fixed` |
| FPA / FCA (`FCA :Feb-26`) | Fuel price/cost adjustment, **for an earlier reference month** printed next to it or in a note | `fpa` (and Q3's month) |
| QTA / Uniform Quarterly Adjustment | Quarterly tariff adjustment | `quarterly_adjustment` |
| Additional Surcharge (PHL), F.C Surcharge | Surcharges | `surcharge` |
| Meter/Service Rent | Rent | `meter_rent` |
| Subsidies, relief | Government subsidy, **negative** | `subsidy` |
| Electricity Duty (ED) | Provincial duty | taxes `electricity_duty` |
| Sales Tax u/s 3(1), GST, GST on FPA | Sales tax | taxes `gst` |
| Income Tax | | taxes `income_tax` |
| MUCT (KMC) | KE municipal utility charge, printed under taxes | taxes `municipal_tax` |
| Extra/Further Tax, TV Fee | | taxes `other_tax` |
| Arrears / Previous Dues / Opening Balance | Carried-forward dues. KE "Previous Dues" = Opening Balance − Payments | `arrears` (sign as printed) |
| LPS / L.P Surcharge | Late payment surcharge, sometimes tiered (KE: 5% then 10%) | Q4; `payable_after_due_date` = highest late amount |
| CR suffix | Credit → negative number | `54770CR` → `-54770` |
| NET METERING CONNECTION, multiple import/export meter rows, negative history units, "Export" | Solar net-metered connection | Q1 |
| EX (status in IESCO/LESCO history) | Bill status code. Don't assume a meaning; describe it as printed | Q8 caution |

## Provider layouts (summary; details in `references/provider-layouts.md`)
**KE (file prefix `KESC`, provider `KE`)**: orange design.
- Header: `Bill Month: Apr-26`, `Issue Date`. Customer box: Sanc Load, Conn Load, Tariff.
- Big tiles: Amount Due, Current Month (units = Rs), Previous Dues, Due Date (with "Till … Rs.x" late tiers).
- "Bill Calculation" table: itemised charges, an **Electricity Charges** subtotal, tax lines, a **Taxes and Duties** subtotal, "Electricity Charges for current month" (= current_bill), Opening Balance, Payments/Adjustment, Previous Dues, Current Bill Amount, Amount Payable within Due Date, Late Payment Surcharge 5%/10%, Amount Payable … with 5%/10% LPS (take the **highest**).
- Reading Date sits inside the Bill Calculation header.
- **History:** "13 Month Usage History" is a **bar chart with values printed inside the bars** (vertical text) and month labels below; the current month is the dark bar. "Billing & Payment History" shows **only 3 months** of billed and paid amounts. Q8 must say payments are only shown for those months.
- Footer shows the percentage split (e.g. 83.39% energy, 16.61% taxes).

**LESCO**: green/blue design, often a **phone photo (tilted, perspective, shadows)**.
- Consumer Detail: SAN LOAD, TARIFF (e.g. `A-1b(03)T`; can overlap the "TARIFF CATEGORY" text), BILL MONTH `JUL 2026`, READING DATE / ISSUE DATE `17 JUL 26`, DUE DATE.
- Meter Info: **can have several rows** (net metering: import/export and peak/off-peak). Pick the row that matches billed units; if ambiguous, return null rather than guessing.
- Bill Charges Breakdown (front page): Total Electricity Charges, Subsidies, Net Electricity Charges, Taxes, Current Bill, Grand Total, Arrears, Installment, Adjustments. **Itemised lines may be absent** (they're on the back page, which isn't supplied). Then taxes = `[]` with total_taxes = the combined amount.
- "NOT TO BE PAID" / CR amounts on credit bills.
- **Bill History:** a table of MONTH, STATUS, UNITS, BILL (RS.), PAYMENT (RS.) in two 6-month columns (12 months). Net-metered bills show **negative units/bills**.

**IESCO**: same family as LESCO (PITC format).
- Consumer Detail: SAN LOAD, TARIFF (`A-1A(01)`), BILL MONTH `SEP 26`, READING/ISSUE DATE, DUE DATE.
- Bill Charges Breakdown: Total Electricity Charges, Subsidies, Net Electricity Charges (with a %), Taxes (with a %), Current Bill, Arrears, Installment, Adjustments, W.E Credit, Total FPA, Grand Total.
- An Urdu note often states which month's FPA is charged and the subsidy amount. Translate it for Q3.
- L.P Surcharge row with two amounts; Payable After Due Date has tiers (Till / After). Take the highest.
- **Bill History:** a 12-month table (MONTH, STATUS, UNITS, BILL, PAYMENT).

## Traps seen in real bills
1. Grey redaction boxes overlap values (e.g. KE "PAID" stamp, invoice numbers). An overlapped value is null, never inferred.
2. Two-digit years: `26` → 2026; `Apr-26` is April 2026, **not** the 26th.
3. KE `Payments/Adjustment -2,577.00` is a payment, not a charge.
4. Charges vs taxes are decided **by the section the line is printed in**, not by its name.
5. Skip charge lines printed as 0 or blank.
6. "Amount Payable within Due Date" is often rounded (3,430) while current_bill is exact (3,430.24). Both are correct as printed. **Never reconcile them.**
7. Units in history can be negative (net metering). Averages, max and trends must handle that and say so.
8. History month order differs by provider (KE oldest→newest left to right; LESCO/IESCO two columns). Always normalise to (YYYY-MM, units) pairs with an explicit month, never by position alone.
9. PII appears next to wanted values (reference no., consumer ID, meter no., NTN/GST registration no.). Never emit them.
