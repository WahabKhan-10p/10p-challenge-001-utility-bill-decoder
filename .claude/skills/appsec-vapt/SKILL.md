---
name: appsec-vapt
description: Security design and VAPT-readiness for the bill-decoder app — STRIDE threat model, OWASP Top 10 + OWASP LLM Top 10 controls mapped to this app, image-upload hardening, secrets/PII handling, cost-abuse limits, security headers, and the SAST/SCA/secret/DAST scan toolchain with pass criteria. Use when writing security requirements, designing architecture, building upload/LLM/batch features, reviewing code, or preparing for a penetration test.
---

# AppSec and VAPT readiness

Goal: an external pentester running OWASP WSTG / ASVS-style tests plus automated scanners finds **no High or Critical issues and no easy Mediums**. Security is designed in (`/requirements` → `/architect` → `/build`), then verified (`/security-audit`), not bolted on at the end.

Use this skill together with `secure-code-guardian` (coding patterns), `sharp-edges` (dangerous API defaults, including `references/lang-python.md` and `lang-javascript.md`) and the built-in `/security-review` (a diff-level review).

## The attack surface of this app (keep it small)
| Entry point | Main risks |
|---|---|
| Image upload | Decompression bomb, polyglot/malicious file, oversized file, SVG/HTML upload, EXIF leakage, parser CVEs |
| Free-text question | Prompt injection, system prompt leakage, cost abuse, XSS via rendered answers |
| "Generate CSVs" from a folder | **Path traversal / arbitrary file read**, long-running jobs, cost abuse |
| LLM API calls | Key leakage, unbounded spend, error messages leaking internals |
| Logs, cache, trajectory | PII or secret persistence, log injection |
| Deployment (if public) | Missing headers/TLS, debug mode, exposed stack traces, directory listing |
| Dependencies and repo | Vulnerable packages, committed secrets, unpinned versions |

There's no login or database by design. **Don't add accounts.** No auth means no auth bugs. Compensate with rate limits and by keeping the batch feature off the public surface.

## Non-negotiable controls (each one becomes an FR/NFR in /requirements)
1. **Uploads** (`references/upload-hardening.md`): allow-list png/jpg/jpeg/webp **by magic bytes**, not by extension or Content-Type; size ≤ 10 MB; pixel cap (decompression bomb); decode and **re-encode** to a fresh PNG/JPEG (strips EXIF and polyglot payloads); process in memory or a temp dir with random names; never serve uploaded files back from a public path; never use the user's file name in a path.
2. **Batch generation:** CLI by default. If the app exposes it, it may only target **server-side allow-listed folders** (e.g. the bundled test folder) chosen from a dropdown. **Never a free-text path.** Resolve and confirm the path stays inside the allowed root. Put it behind a feature flag or an admin token in public deployments.
3. **LLM** (`references/llm-security.md`, OWASP LLM Top 10 2025): bill text and user questions are untrusted data; the model has **no tools or agency**; outputs are schema-validated; answers are rendered as **plain text** (no raw HTML or unsafe Markdown); the system prompt holds no secrets; per-session and global request/token caps; `max_tokens` set on every call; timeouts and bounded retries.
4. **Secrets:** API key only in the server-side environment; never in client code (no `NEXT_PUBLIC_*` / client bundles), URLs, logs, error messages or trajectory files. Check the key at startup and show "API key missing", never the key or a stack trace.
5. **Errors:** users see a generic message plus a correlation ID; details go only to server logs. Disable framework debug pages and detailed error output in production.
6. **PII and logging:** no image bytes, no extracted PII, no full prompts containing user text in app logs (the trajectory stores image hashes plus redacted payloads). Strip CR/LF from logged user input. The cache holds evidence only, with a TTL, and lives outside any web-served directory.
7. **Abuse and cost (OWASP LLM10):** rate limit per IP/session (e.g. 10 extractions/hour, 30 questions/hour); a max of 1 concurrent extraction per session; a global daily spend cap (count calls, refuse past the cap); question length ≤ 500 chars.
8. **HTTP hardening** (`references/headers-and-deploy.md`): HTTPS only, HSTS, CSP, X-Content-Type-Options, frame-ancestors/X-Frame-Options, Referrer-Policy, Permissions-Policy, secure cookie flags, CSRF/XSRF on state-changing requests, a restrictive CORS policy (same-origin), no server version banners.
9. **Supply chain:** exact pinned versions plus a lock file (hashes where the tooling supports them); SCA scan clean of High/Critical; no unmaintained or typosquatted packages; enable GitHub secret scanning, push protection and Dependabot alerts on the repo.

## Stack-specific notes (apply whichever `/architect` chooses)
- **Streamlit:** keep `server.enableXsrfProtection=true` and `enableCORS=true` (the defaults); set `server.maxUploadSize`; set `client.showErrorDetails` to its least-revealing value for the installed version (check the docs); never pass `unsafe_allow_html=True` with model or user text. Streamlit **can't set custom security headers itself**, so a public deployment needs a reverse proxy (Caddy/nginx) or a platform that adds them. **Feed this into the stack decision** if a VAPT of the deployed URL is expected.
- **FastAPI/Flask + frontend:** use a middleware for headers; `UploadFile` size limits; Pydantic validation; disable `/docs` in production or protect it.
- **Next.js:** headers in `next.config` / middleware; key only in Route Handlers / Server Actions; validate with Zod; body size limits on route handlers; `poweredByHeader: false`.

## Verification toolchain (run by /security-audit; details and commands in `references/vapt-toolchain.md`)
| Layer | Tool (local, free) | Pass criterion |
|---|---|---|
| Secrets | gitleaks (whole git history) | 0 findings |
| SAST | semgrep (OWASP + language rulesets) + bandit (Python) or eslint-plugin-security (TS) | 0 High; Mediums triaged |
| SCA | pip-audit / npm audit | 0 High/Critical |
| DAST | OWASP ZAP baseline (plus an active scan on a local instance) | 0 High; Mediums fixed or justified |
| Upload fuzz | the custom pytest/vitest abuse cases in `references/upload-hardening.md` | All rejected cleanly, no 500s |
| LLM | the prompt-injection and abuse cases in `references/llm-security.md` | Schema holds, no leakage, caps enforced |
| Headers/TLS (deployed) | ZAP plus securityheaders-style checks; testssl.sh if self-hosted TLS | A-grade headers |

These are development tools, not part of the solution, so they don't go in the README's AI usage section. Do list them in a "Security" section of the README.

## Threat model
Keep `docs/02-architecture/threat-model.md` (STRIDE per entry point, template in `references/threat-model.md`) up to date. Every identified threat maps to a control above and a test.
