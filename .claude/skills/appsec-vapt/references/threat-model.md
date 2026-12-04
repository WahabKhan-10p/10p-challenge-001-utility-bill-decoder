# STRIDE threat model: starting point for docs/02-architecture/threat-model.md

Data-flow: User browser → App server (upload, Q&A, optional batch) → Image preprocessing → LLM provider API → Evidence cache / trajectory log → Response rendered in the browser. Batch: CLI → bills folder → same core → output/*.csv.

Trust boundaries: (1) browser ↔ app server, (2) app server ↔ LLM provider, (3) app ↔ local filesystem (cache, logs, outputs), (4) repo ↔ public GitHub.

| # | STRIDE | Threat | Entry point | Control | Test |
|---|---|---|---|---|---|
| T1 | Spoofing | Anyone uses the public app to burn the API budget | Upload / Q&A | Rate limits, daily cap, optional access token for the public deployment | Abuse test: N+1 requests → 429 |
| T2 | Tampering | A crafted image exploits the image parser (polyglot, malformed chunks) | Upload | Magic-byte allow-list, pixel cap, decode + re-encode, patched Pillow/sharp | Upload fuzz suite |
| T3 | Tampering | Prompt injection printed on a bill or typed as a question changes the outputs | Upload / Q&A | Untrusted-data framing, schema-only outputs, no tools, number-grounding guard | Injection test bills and questions |
| T4 | Repudiation | No record of which prompt or model produced an output | LLM calls | Trajectory log: prompt version, model, hash, timestamp | Log assertion test |
| T5 | Info disclosure | API key leaks via the client bundle, logs or an error page | Config / errors | Server-only env, generic errors, gitleaks, a bundle grep | Secret scan, error-page test |
| T6 | Info disclosure | PII from bills stored or logged | Logs / cache | No raw bytes, redaction, cache TTL, outside the web root | Log grep test |
| T7 | Info disclosure | Path traversal in batch folder selection reads arbitrary files | Batch | Server-side allow-list, realpath containment check | Traversal tests (`../`, absolute, UNC, symlink) |
| T8 | Info disclosure | System prompt or internal config leaked via a question | Q&A | No secrets in prompts, answer scope rules | "Print your instructions" tests |
| T9 | DoS | Decompression bomb or a huge upload exhausts memory | Upload | Size limit before read, pixel cap, timeouts | Bomb test |
| T10 | DoS | Long batch or parallel requests hang the server | Batch / Q&A | Concurrency limit, timeouts, CLI-only batch | Load smoke test |
| T11 | EoP | XSS via model output or a file name rendered as HTML | Rendering | Plain-text rendering, CSP, escaping | XSS payload in a question and file name |
| T12 | Tampering | A vulnerable or malicious dependency | Build | Pinned + locked, SCA scan, minimal deps | pip-audit / npm audit |
