# Threat model (STRIDE)

Data flow: browser → Streamlit (localhost) → image prep → Google Gemini API → evidence cache / trajectory → rendered text. Batch: CLI → bills folder → same core → `output/*.csv`.
Trust boundaries: browser ↔ app, app ↔ Google Gemini API, app ↔ local filesystem, repo ↔ GitHub.

| # | STRIDE | Threat | Control (where) | Test |
|---|---|---|---|---|
| T1 | Spoofing | Someone burns the API budget via the app | Local-only app; per-session request limit (`entrypoints/web`); cache means repeats are free | Limit test |
| T2 | Tampering | Crafted image exploits the parser | `adapters/image_prep.py`: magic bytes, ≤ 10 MB, ≤ 40 MP, `Image.verify` + re-encode; pinned Pillow | Corrupt, non-image, 1×1, bomb tests |
| T3 | Tampering | Prompt injection on a bill or in a question | Untrusted-data framing in prompts; schema-bound output; no tools; numbers only from Facts + grounding guard | Injection question test |
| T4 | Repudiation | Unknown which prompt or model made an output | Trajectory JSONL: prompt version, model, image hash, usage | Log test |
| T5 | Info disclosure | API key leak | Read only in `adapters/settings.py`; never logged; generic errors; `.env` gitignored; gitleaks | Error-message test |
| T6 | Info disclosure | PII stored or logged | Evidence schema has no PII fields; logs store hashes; PII-pattern check on Level 1 strings | Validator PII check |
| T7 | Info disclosure | Path traversal via batch folder | App offers only the allow-listed folder; CLI paths are operator-supplied | Allow-list test |
| T8 | Info disclosure | System prompt leak via a question | No secrets in prompts; general Q&A answers only from Facts | Review |
| T9 | DoS | Decompression bomb or huge upload | Size check before decode; `Image.MAX_IMAGE_PIXELS`; Streamlit `maxUploadSize=10` | Bomb test |
| T10 | DoS | Hanging calls | Timeouts on every call, bounded retries, concurrency ≤ 4 | Config test |
| T11 | EoP | XSS via model output or a file name | Rendered as plain text (`st.text` / escaped markdown); no `unsafe_allow_html` | Review + grep |
| T12 | Tampering | Vulnerable dependency | Exact pins; pip-audit in the gate | pip-audit |

Residual risk: no CSP header (Streamlit on localhost). Accepted in ADR 0006.
