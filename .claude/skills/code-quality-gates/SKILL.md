---
name: code-quality-gates
description: Enforceable code-quality standard for this project — automated gates (format, lint, strict types, complexity, layer-boundary contracts, dead code, coverage thresholds, security lint) for Python or TypeScript, CI workflow, pre-commit, and coding conventions (naming, errors, typing, logging, config, docs). Use when scaffolding the repo, writing or reviewing any code, setting up CI, or before claiming a task done.
---

# Code quality gates

"Clean code" is enforced by machines first and reviewed by people second. Judges score **engineering quality: clean, well-organised code that handles errors gracefully**. Every rule below is either automated in one `check` command or verified in `/review`.

Pairs with: `clean-code` (principles), `improve-codebase-architecture` (structure), `test-driven-development`, `code-reviewer`, the built-in `/simplify` (cleanup pass on a diff) and `/code-review` (bug hunt on a diff), and `appsec-vapt` (security lint is part of the gate).

## The gate: one command, run locally, in pre-commit (fast subset) and in CI
| Gate | Python | TypeScript | Threshold |
|---|---|---|---|
| Format | `ruff format --check` | `prettier --check` | 0 diffs |
| Lint | `ruff check` (rules in `references/python.md`) | `eslint` with `typescript-eslint` strict-type-checked | 0 errors, 0 warnings |
| Types | `mypy --strict` (or pyright strict) | `tsc --noEmit` with strict + `noUncheckedIndexedAccess` | 0 errors; no bare `Any`/`any` in domain |
| Complexity | ruff `C901` max-complexity 10, `PLR0913` max-args 5 | eslint `complexity: 10`, `max-params: 4`, `max-lines-per-function: 50` | Hard fail |
| Architecture | `import-linter` layers contract | `dependency-cruiser` rules | Domain imports nothing outward |
| Dead code | `vulture --min-confidence 80` | `knip` | 0 findings or allow-listed |
| Tests + coverage | `pytest --cov --cov-fail-under=85` | `vitest run --coverage` with thresholds | ≥ 95% domain, ≥ 85% overall, branch coverage on |
| Security lint | ruff `S` rules + `bandit -ll` | `eslint-plugin-security` | 0 High |
| Deps | `pip-audit` | `npm audit --audit-level=high` | 0 High/Critical |
| Secrets | `gitleaks` (pre-commit) | same | 0 |
| Domain eval | golden eval script | same | No regression vs the last recorded score |

Config and copy-paste setups: `references/python.md`, `references/typescript.md`. CI workflow: `references/ci.md`.

**Rules for the gate itself**
- Never weaken a threshold or add `# noqa` / `type: ignore` / `eslint-disable` to get green without a one-line justification comment naming the rule. `/review` lists every suppression.
- Any gate config change is its own commit (`chore(quality): …`) with the reason.
- "Done" means the full gate passes and its output is pasted (`verification-before-completion`).

## Coding conventions (checked in /review)
**Structure**
- Folder per layer: `domain/`, `application/`, `ports/`, `adapters/`, `entrypoints/` (cli, web). The domain is pure: no I/O, no SDK, no framework, no env reads, no `datetime.now()` (inject a clock).
- One concept per module. Functions ≤ ~30 lines, doing one thing at one level of abstraction. No module over ~300 lines.
- Composition root: dependencies are wired in one place per entrypoint (no global singletons, no service locators).

**Naming**
- Domain language from `pk-bill-domain` (`units_consumed`, `fpa`, `late_payment_tiers`), not `data`, `info`, `tmp`, `res`, `obj`.
- Functions are verbs (`parse_amount`, `classify_charge_line`), booleans are predicates (`is_net_metered`), constants are UPPER_SNAKE with units in the name (`MAX_UPLOAD_BYTES`, `LLM_TIMEOUT_SECONDS`).

**Types and data**
- Typed, immutable value objects for the domain (frozen dataclasses / Pydantic models with `frozen=True`; TS `readonly` types). Money is `Decimal` (Python) or integer paisa / a decimal library (TS), **never binary float** for calculations.
- Parse, don't validate: raw model output → a validated model at the boundary; the inner code never sees `dict[str, Any]`.
- Enums or Literal types for charge and tax types and providers. No stringly-typed switches.

**Errors**
- A domain error hierarchy (`BillUnreadableError`, `ExtractionSchemaError`, `ModelUnavailableError`, `ConfigError`). Adapters translate SDK/IO exceptions into these. Entrypoints map them to user messages and exit codes in **one** place.
- No bare `except:` / `catch {}`; no swallowed errors; no `print` for diagnostics. Every `except` either handles, translates or re-raises with context.
- Partial-failure policy is explicit: one bad bill never aborts the batch.

**Config and logging**
- One typed settings object loaded from env at startup, validated (fail fast with a clear "missing ANTHROPIC_API_KEY" message). No `os.environ` / `process.env` reads outside it.
- Structured logging (key=value or JSON) with a correlation ID per bill or request. Levels used properly. No PII or secrets (see `appsec-vapt`).

**Tests**
- Test names state the behaviour (`test_cr_suffix_becomes_negative_amount`). Arrange-Act-Assert. One reason to fail.
- Unit tests never hit the network: the LLM is behind a port with a fake. Recorded-response fixtures for adapter tests. Live-model tests are marked and opt-in (`-m live`).
- Property-based tests for the parsers and calculators (`property-based-testing`).

**Docs**
- A docstring or JSDoc on every public function in domain and application (what, not how). Comments explain *why*, never *what*. No commented-out code.
- The README and ADRs stay in sync with the code.

**Git**
- Small Conventional Commits; the gate passes before each commit (pre-commit fast subset), full gate in CI. No generated outputs committed except `output/*.csv` from the solution.
