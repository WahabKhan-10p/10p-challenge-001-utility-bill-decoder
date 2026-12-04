# 0005. Cache evidence by prepared-image SHA-256 + prompt version + model

- Status: Accepted
- Date: 2026-12-04

## Context
Without sampling controls, two runs could differ. The judge may re-run the solution. The app and the CSV must agree.

## Decision
JSON files in `source/.cache/evidence/<sha256>__<prompt_version>__<model>.json`. The batch and the app share the cache. Raw image bytes are never stored.

## Consequences
Re-runs are free and byte-identical. Changing the prompt version invalidates the cache by design. `--refresh` forces re-extraction.
