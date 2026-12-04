# Provider layouts: field-location notes

Fill this in during golden-set labelling (`/golden`). One block per training/test bill reviewed. Record **where** each value was found and anything surprising. Never record PII.

## KESC_0008 (train): KE, scanned PDF render, clean
- bill_month: header "Bill Month: Apr-26" → 2026-04 · issue_date: "Issue Date: 07-Apr-2026"
- reading_date: Bill Calculation header "Reading Date: 03-Apr-26" · due_date: tile "21st Apr 2026"
- tariff A1-R, Sanc Load 3 (Conn Load 3 is separate)
- readings: "Electricity You Have Used", Energy row 8819 → 8970, 151 units
- charges (Bill Calculation): Fixed 900.00 · Variable Upto 100 Units 1,054.00 · Variable Upto 200 Units 663.51 · Uniform Quarterly Adjustment 52.91 · FCA :Feb-26 125.27 · Additional Surcharge (PHL) 64.93 → subtotal "Electricity Charges" 2,860.62
- taxes: Electricity Duty 29.41 · Sales Tax u/s 3(1) 520.21 · MUCT (KMC) 20.00 → "Taxes and Duties" 569.62
- current_bill 3,430.24 · Previous Dues −0.53 (arrears) · payable within 3,430 · after: 3,574 (5%) and 3,716 (10%) → 3716
- history: 13-month bar chart Apr-25 … Apr-26: 141,138,197,239,203,176,173,187,124,96,88,115,[151 current]
- payments: only 03/26, 02/26, 01/26 shown

## LESCO_0005 (train): LESCO, phone photo, tilted, net-metered
- 4 meter rows (net metering); front page only, no itemised charges
- Current Bill 54770CR, Arrears −75496, "NOT TO BE PAID", history with negative units
- TODO during /golden: confirm the units_consumed row and the charges mapping for summary-only bills

## IESCO_0004 (train): IESCO, screenshot, small text
- SAN LOAD 3, TARIFF A-1A(01), BILL MONTH SEP 26, reading 25 SEP 26, issue 26 SEP 26, due 08 OCT 26
- readings 9301 → 9459, 158 units · L.P surcharge 139 / 277 · after due: 3,674 / 3,812 → 3812
- Breakdown: Total Electricity Charges 6102 · Subsidies 3332 · Net Electricity Charges 2770 · Taxes 498 · Current Bill 3267 · Total FPA 267 · Grand Total 3535
- Urdu note: the FPA (267) is for a prior month; translate it
- TODO during /golden: decide the charges[] mapping for summary-only breakdowns (see the open question in level1-extraction)

## KESC_0004 (train): KE, net-metered (Customer Type NM)
- 4 meter rows (Energy Off Peak/Peak, Import Off Peak/Peak) → previous/current reading null per D-03; headline "901 units"
- Charges include **two** Uniform Quarterly Adjustment lines (-1,442.74 and 61.10) → two separate entries; FCA :Apr-26 354.19
- Net Metering Benefit -114,640.13 and Outstanding Balance sit below the current-month total → not charges (D-04)
- All LPS amounts and Amount Due are 0; Previous Dues -91,877.02

## LESCO_0006 (train): LESCO photo, commercial A-2a(04)
- Taxes printed only as a combined 1,723.51 → taxes [] / total_taxes 1723.51
- Arrears printed "39411 / 2"; Grand Total 44912 = Current Bill 5501 + 39411 (D-05)
- LP surcharge 176/351; payable after 45088 / 45263 → 45263
- History: 12 rows AUG 25–JUL 26 with gaps in the payment column (Q8 evidence)

## LESCO_0001 (test): LESCO clean render
- Summary breakdown with Total FPA 471. The Urdu note says the FPA is for July 2026 (Q3); subsidy 566
- After-due labels are garbled ("Till 01--CT"); amounts 8,906 / 9,245 → 9245 (D-06)
- History table has STATUS "EX" on several months
