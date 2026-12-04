---
description: Run the full code-quality gate (format, lint, strict types, complexity, layer contract, dead code, coverage, security lint, deps) and report
argument-hint: [optional path or "fix" to auto-apply safe formatter/lint fixes]
---
Use the `code-quality-gates`, `clean-code`, `improve-codebase-architecture` and `verification-before-completion` skills.

Scope: $ARGUMENTS (default: the whole codebase)

Steps:
1. Run the project's `check` command (see the `code-quality-gates` references for the chosen stack). If the gate isn't set up yet, say which pieces are missing and propose the scaffold. Don't pretend it passed.
2. Paste the summary output of each gate with pass/fail.
3. If the argument is `fix`: apply only the mechanical fixes (formatter, the auto-fixable lint rules), then re-run the gate.
4. List every suppression (`noqa`, `type: ignore`, `eslint-disable`, coverage excludes) with its justification. Flag any that lack one.
5. Review the conventions that tools can't check (naming in the domain language, error-translation boundaries, composition root, docstrings, test naming) and report the violations with `file:line`.
6. Optionally run the built-in `/simplify` on recent changes for cleanup suggestions.
Report the results honestly. "Pass" only if every gate is green.
