---
description: Phase 2b. Hand-label the training bills into golden Level 1 JSON + Level 2 answers for eval
argument-hint: [bill_id, e.g. KESC_0004, or "all"]
---
Use the `pk-bill-domain`, `level1-extraction`, `level2-answering` and `llm-evaluation` skills.

Target: $ARGUMENTS (default: every bill in `Challenge - 001/train/bills/`)

This is the ground truth for every later accuracy claim, so be careful rather than fast.

For each bill:
1. View the image. Transcribe every Level 1 field **as printed** following brief §5. Use null where a value is covered, blank or unreadable. No PII.
2. Transcribe the 12-month history (month, units, bill, payment, status) and the Level 2 evidence (LPS tiers, FPA reference month, net-metering signals).
3. Save `samples/expected/<bill_id>.level1.json` and `samples/expected/<bill_id>.evidence.json`.
4. Write a reference answer for each of the 12 questions, computed by hand from that evidence (show the arithmetic in a `working` field) → `samples/expected/<bill_id>.level2.json`.
5. Add the layout notes to `.claude/skills/pk-bill-domain/references/provider-layouts.md`.
6. List every value you weren't sure of and **ask the user to confirm it against the image**. Golden data isn't final until the user has checked it.

Note: these are the organisers' already-redacted training bills, so they're safe to label. KESC_0008's Level 1 JSON must match the brief's worked example where the brief shows it.
