# CI: GitHub Actions (`.github/workflows/ci.yml`)

Runs on every push and PR to `develop` and `main`. **No API key in CI**: tests use fakes or recorded fixtures; `live`-marked tests are skipped. The batch CSV generation isn't run in CI (it needs the key); the CSV **validator** runs against the committed `output/` files.

Jobs (fail fast, cache deps):
1. `quality`: set up the pinned runtime → install the locked deps → run the project's `check` command (format, lint, types, architecture contract, dead code, tests + coverage, security lint, dependency audit).
2. `secrets`: gitleaks over the full history (`fetch-depth: 0`).
3. `outputs`: run the CSV validator on `output/level1.csv` and `output/level2.csv` once they exist.

Pin action versions to full commit SHAs, or at least major tags, from official publishers (`actions/checkout`, `actions/setup-python` / `actions/setup-node`, `gitleaks/gitleaks-action`). Set `permissions: contents: read` at the top level.

A green CI badge in the README is cheap evidence of engineering quality for the judges.
