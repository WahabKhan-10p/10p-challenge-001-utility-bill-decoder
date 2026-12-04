# VAPT toolchain: commands and pass criteria

All tools are free and run locally. Pin their versions in a dev-requirements or devDependencies file. **Before relying on a command, check its flags against the installed version's `--help`**; CLIs change.

## 1. Secrets: gitleaks
```
gitleaks git -v .            # gitleaks v8.19+ (older: gitleaks detect --source . -v)
```
Scan the whole history, not just the working tree. Pass: 0 findings (allow-list doc placeholders like `sk-ant-...` in `.claude/skills/claude-api/**` via `.gitleaks.toml`, not by disabling rules). Recommended: run it as a pre-commit hook.

## 2. SAST
```
semgrep scan --config p/owasp-top-ten --config p/secrets --config p/python --error .     # or p/typescript, p/nextjs
bandit -r source -ll                       # Python only
npx eslint . --ext .ts,.tsx                # TS only, with eslint-plugin-security enabled
```
Pass: 0 High; each Medium fixed or justified in the report.

## 3. SCA (dependencies)
```
pip-audit -r source/requirements.txt       # Python
npm audit --omit=dev --audit-level=high    # Node
```
Pass: 0 High/Critical in runtime deps. Upgrade where possible; otherwise document why it isn't exploitable.

## 4. DAST: OWASP ZAP against the locally running app
```
docker run --rm -t ghcr.io/zaproxy/zaproxy:stable zap-baseline.py -t http://host.docker.internal:<port> -r zap-baseline.html
# active scan, LOCAL INSTANCE ONLY, never against infrastructure you don't own:
docker run --rm -t ghcr.io/zaproxy/zaproxy:stable zap-full-scan.py -t http://host.docker.internal:<port> -r zap-full.html
```
Pass: 0 High; Medium header/cookie findings fixed (see `headers-and-deploy.md`). Note: a ZAP spider gets little from a websocket app (Streamlit), so complement it with the manual cases below.

## 5. Manual / scripted pentest cases (WSTG-aligned)
- Upload abuse table (`upload-hardening.md`).
- Prompt-injection set (`llm-security.md`).
- Path traversal on any folder or file parameter: `../`, `..\\`, absolute paths, `C:\Windows\win.ini`, UNC `\\host\share`, URL-encoded `%2e%2e%2f`, symlinks inside the allowed root.
- Error handling: missing API key, invalid key, provider 429/500/timeout → generic message, no stack trace, no key echoed.
- Rate limiting: burst uploads and questions → 429 with Retry-After.
- XSS: payloads in the question, the file name, and the model output → rendered as text.
- CSRF/XSRF: state-changing requests without the token are rejected (framework default kept on).
- Information leakage: `/docs`, `/debug`, `/.env`, `/.git/` and source maps aren't reachable in production.

## 6. Repo hygiene (GitHub settings, done by the user)
- Enable secret scanning plus push protection, Dependabot alerts, and branch protection on the default branch.

## Report
`/security-audit` writes `docs/04-qa/security-report.md`: tool versions, the commands run, raw counts per severity, each finding with its OWASP/ASVS reference, status (fixed / accepted with justification) and evidence. **Scanner output is pasted, not paraphrased.**
