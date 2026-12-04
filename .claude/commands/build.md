---
description: Phase 6. Implement one plan task test-first, following clean architecture
argument-hint: <task ID from docs/05-plan/plan.md>
---
Use the `test-driven-development`, `clean-code`, `secure-code-guardian`, `appsec-vapt`, `code-quality-gates` and `verification-before-completion` skills, the domain skills that apply (`pk-bill-domain`, `level1-extraction`, `level2-answering`, `challenge-submission`), `claude-api` and `prompt-engineer` for anything that touches the model, and the stack skills listed in CLAUDE.md.

Task: $ARGUMENTS (read it in @docs/05-plan/plan.md)

Rules:
1. Write the failing test first, run it and watch it fail. Then write the minimal code to pass, then refactor.
2. Respect the layers in `docs/02-architecture/architecture.md`. The domain layer never imports the SDK, the UI or the filesystem.
3. The model transcribes; code parses, classifies and calculates. Validate every model response against the schema. Never let the model invent or compute a number.
4. Prompts are loaded from versioned files. Every model call goes through the trajectory logger (redacted).
5. No PII in logs. Secrets come only from env vars. Don't add a dependency without pinning its version. For anything touching uploads, user questions, file paths, model output rendering or errors, write the matching `appsec-vapt` abuse test first.
6. If the task touches extraction or answering, run the golden eval and report the score change.
7. Before saying it's done: run the full `check` gate from `code-quality-gates` (format, lint, types, complexity, layer contract, dead code, coverage, security lint), plus the CSV validator if outputs changed. Paste the output and tick the task in the plan. Never weaken a threshold or add an unjustified suppression to get green.
