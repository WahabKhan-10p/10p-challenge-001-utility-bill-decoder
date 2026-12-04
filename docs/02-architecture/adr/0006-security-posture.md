# 0006. Security posture: local app, no auth, CLI-first batch

- Status: Accepted
- Date: 2026-12-04

## Context
The app runs on localhost for the judge; there's no public deployment (spec §9). Threats are mostly malicious files, prompt injection, cost abuse and leaks of the key or PII.

## Decision
No login. Upload hardening (magic bytes, size and pixel caps, re-encode). Batch from the app runs only on server-side allow-listed folders. Questions capped at 500 chars, with a per-session request limit. Output rendered as plain text. Typed errors mapped to generic messages. The key is read only from the env. Pinned deps with pip-audit and bandit in the gate.

## Consequences
Streamlit can't set custom CSP headers; that's acceptable for localhost and recorded in the threat model. A public deployment would need a reverse proxy with headers and an access token first.
