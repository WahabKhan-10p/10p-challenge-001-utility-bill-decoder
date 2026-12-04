# Python quality setup (use if /architect picks Python)

Check the tool versions with `pip index versions <pkg>` / PyPI at scaffold time and **pin exact versions** in `requirements-dev.txt`: ruff, mypy, pytest, pytest-cov, hypothesis, import-linter, vulture, bandit, pip-audit, pre-commit.

## pyproject.toml (starting point)
```toml
[tool.ruff]
line-length = 100
target-version = "py312"          # match the runtime chosen in /architect

[tool.ruff.lint]
select = ["E","W","F","I","N","UP","B","C4","C90","SIM","RET","ARG","PTH","ERA","PL","PT","RUF","S","TID","BLE","DTZ","T20"]
ignore = []
[tool.ruff.lint.mccabe]
max-complexity = 10
[tool.ruff.lint.pylint]
max-args = 5
max-branches = 10
max-returns = 4
[tool.ruff.lint.per-file-ignores]
"tests/**" = ["S101", "PLR2004"]   # asserts and magic numbers are fine in tests

[tool.mypy]
strict = true
warn_unreachable = true
disallow_any_explicit = false       # set true for the domain package via an override
[[tool.mypy.overrides]]
module = "bill_decoder.domain.*"
disallow_any_explicit = true

[tool.pytest.ini_options]
addopts = "-q --strict-markers --cov=bill_decoder --cov-branch --cov-report=term-missing --cov-fail-under=85"
markers = ["live: calls the real model API (opt-in)"]

[tool.coverage.report]
exclude_also = ["if TYPE_CHECKING:", "raise NotImplementedError"]

[tool.importlinter]
root_package = "bill_decoder"
[[tool.importlinter.contracts]]
name = "Clean architecture layers"
type = "layers"
layers = [
  "bill_decoder.entrypoints",
  "bill_decoder.adapters",
  "bill_decoder.application",
  "bill_decoder.ports",
  "bill_decoder.domain",
]
[[tool.importlinter.contracts]]
name = "Domain is pure"
type = "forbidden"
source_modules = ["bill_decoder.domain"]
forbidden_modules = ["anthropic", "streamlit", "fastapi", "PIL", "requests", "httpx", "os", "pathlib"]
```
The package name `bill_decoder` is a placeholder; use the name chosen in /architect. Domain coverage ≥ 95%: enforce it with a second `coverage report --include="*/domain/*" --fail-under=95` step.

## check script (`scripts/check.sh` or a `make check` / `nox` session)
```
ruff format --check .
ruff check .
mypy .
lint-imports
vulture src --min-confidence 80
bandit -r src -ll -q
pytest
coverage report --include="*/domain/*" --fail-under=95
pip-audit -r requirements.txt
```

## .pre-commit-config.yaml (fast subset): ruff (lint + format), mypy on changed files, gitleaks. Pin each hook's `rev`.

## Python idioms to enforce in review
- `from __future__ import annotations`; `pathlib` in adapters only; `Decimal` built from `str`, never from float; `datetime` objects timezone-aware (ruff DTZ).
- `@dataclass(frozen=True, slots=True)` or Pydantic v2 models for value objects; `typing.Protocol` for ports.
- No mutable default args; no star imports; no `print` (ruff T20); `logging.getLogger(__name__)`.
- Streamlit: UI code only calls application use cases; keep `st.*` calls out of the core. Wrap the cached resources (client, settings) with `st.cache_resource`.
