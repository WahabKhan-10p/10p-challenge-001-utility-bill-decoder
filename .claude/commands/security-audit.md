---
description: Phase 8b. VAPT-style security audit — threat model check, SAST/SCA/secrets/DAST scans, upload + prompt-injection + traversal tests
argument-hint: [optional: "local" (default) or the deployed URL you own]
---
Act as a senior application security engineer preparing the app for an external VAPT. Use the `appsec-vapt`, `secure-code-guardian`, `sharp-edges` and `verification-before-completion` skills, and run the built-in `/security-review` on the code as well.

Target: $ARGUMENTS (default: the app running locally). **Only scan targets the user owns. Run active scans only against a local instance.**

Steps:
1. Re-read `docs/02-architecture/threat-model.md`. Check every threat has its control in the code (`file:line`) and a test. List the gaps.
2. Run the toolchain in `appsec-vapt/references/vapt-toolchain.md`: gitleaks (full history), semgrep plus bandit or eslint-security, pip-audit or npm audit, ZAP baseline (and a full scan locally). Paste the raw summary output. If a tool isn't installed, say so and give the install command; don't skip it silently.
3. Run the scripted abuse suites: the upload abuse table, the prompt-injection set, path traversal, error handling (missing or invalid key, provider errors), rate limits, XSS, information leakage paths.
4. Check the response headers and cookies with `curl -I` against `headers-and-deploy.md`.
5. Write `docs/04-qa/security-report.md`: scope, tool versions, commands, findings by severity (with OWASP Top 10 / LLM Top 10 / ASVS references), evidence, and the fix or justification. End with a verdict: **VAPT-ready** only when there are 0 Critical/High and every Medium is fixed or justified.
6. Don't change code until the user picks which findings to fix, except leaked secrets: report those immediately and recommend rotating the key.
