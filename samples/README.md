# Sample bills and golden data

- Challenge data lives in `../Challenge - 001/` (train: 5 bills; test: 10 bills plus the CSV templates). Don't copy it here.
- `expected/`: **golden labels for the 5 training bills**, created with `/golden` and verified by the user against the images:
  - `<bill_id>.level1.json`: the exact Level 1 JSON (18 keys)
  - `<bill_id>.evidence.json`: the history, payments, LPS tiers, FPA month and net-metering signals
  - `<bill_id>.level2.json`: reference answers for Q1–Q12, with a `working` field
- `synthetic/`: hand-made edge-case variants (e.g. rotated or cropped copies of training bills) for robustness tests. Safe to commit.
- `real/`: your own personal bills, for local testing only. **Gitignored. Never commit.**
