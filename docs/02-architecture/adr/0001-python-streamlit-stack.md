# 0001. Python 3.14 + Streamlit + LLM SDK (Google GenAI, see ADR 0007)

- Status: Accepted
- Date: 2026-12-04

## Context
A solo build in 2.5 days. It needs a batch CLI and a simple app on one core, exact decimal maths, CSV I/O and image handling. Python 3.14 is the runtime installed on the build machine.

## Decision
Python 3.14, the Google GenAI Python SDK (`google-genai`; originally the Anthropic SDK, replaced per ADR 0007), Pydantic v2 for the schemas, Pillow for image prep, Streamlit for the app, and stdlib `csv`/`decimal`. Quality tools: ruff, mypy --strict, pytest + hypothesis, import-linter, vulture, bandit, pip-audit.

## Options considered
- TypeScript + Next.js: full control of headers, but roughly 2x the UI and plumbing time.
- FastAPI + hand-written HTML: more control than Streamlit, more code.

## Consequences
- The fastest path to a working app. All logic stays in `bill_decoder.*`, and Streamlit is a thin entrypoint.
- Custom security headers are limited. That's acceptable for a local, non-deployed app (spec §9); recorded in the threat model.
