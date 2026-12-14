# Agent harness and software factory

How this repo lets AI agents drive most of the software lifecycle while humans keep the decisions. It is a working setup, not a proposal: every piece below exists in the repo and is tested.

## The loop

```
 human sets scope ──► /factory <task>
                         │
              ┌──────────▼───────────┐
              │ tdd-builder (agent)  │  writes the failing test, then the code
              └──────────┬───────────┘
        every edit ──►  [guard]  blocks forbidden writes     (PreToolUse hook)
                        [post-edit]  format + lint, feeds errors straight back (PostToolUse hook)
              ┌──────────▼───────────┐
              │ qa-evaluator         │  independent: re-runs tests, hunts edge cases
              │ security-auditor     │  independent: appsec-vapt + threat model
              │ design-reviewer      │  independent: layers, LLM-does-maths, prompts
              └──────────┬───────────┘      (run in parallel, read-only, never edit)
                         │ defects go back to the builder (max 2 rounds)
              ┌──────────▼───────────┐
              │ [stop gate]          │  the agent cannot finish while the fast gate is red
              │ scripts/check.py     │  full 9-check gate, run by the orchestrator
              └──────────┬───────────┘
                         ▼
        run record in docs/07-factory/runs/  ──► human reviews and decides to merge
```

## Guides (steer before the agent acts) and sensors (check after)

| Kind | What | Where |
|---|---|---|
| Guide | Project rules, phase gates, scoring contract | `CLAUDE.md` |
| Guide | Domain and engineering knowledge loaded on demand | `.claude/skills/` (bill domain, Level 1/2, quality gates, appsec) |
| Guide | One command per lifecycle phase | `.claude/commands/` (12 phases + `/factory`) |
| Guide | Specialist roles with restricted tools | `.claude/agents/` |
| Sensor | Forbidden-write guard | `source/scripts/harness.py guard` |
| Sensor | Format + lint on every edit | `harness.py post-edit` |
| Sensor | Fast gate before the agent may stop | `harness.py stop` |
| Sensor | Full gate: format, lint, strict types, complexity, layers, dead code, bandit, coverage, pip-audit | `source/scripts/check.py`, CI |
| Sensor | Evidence eval against golden bills | `/qa` |

## What the harness enforces in code

Rules that used to exist only as prose in `CLAUDE.md` are now blocked or caught:

- `output/` is never hand-edited (the CSVs come only from the solution).
- `.env` and `samples/real/` are never written (`.env.example` is allowed).
- Code under `source/src/` may name only the challenge's allowed models.
- Python files are formatted and linted after every edit, so errors reach the agent immediately instead of at the end.
- The agent cannot declare the work finished while format, lint, strict types, layer contracts or tests are red. The Stop hook gives up after one retry per stop, so it can never loop forever.

Every guard block, post-edit lint result and stop-gate result is appended to `source/trajectory/harness/events.jsonl` (project-relative paths and outcomes only, no file contents). That file is the audit trail of how the harness steered the agents.

## Human gates (what stays with people)

- Scope: what is built, and anything outside `docs/05-plan/plan.md`.
- The final decision to merge or submit. Agents do not commit unless asked.
- Interpretation rules for scored behaviour (for example how LESCO totals map to Level 1 fields) are decided by a person and recorded in the README and ADRs.

## Known limits

- The guard sees Edit/Write/MultiEdit calls. A shell redirect from the Bash tool bypasses it, so `output/` is still protected by the "never hand-edit" rule and by CI validating the committed CSVs.
- Hook commands in `.claude/settings.json` point at the Windows virtualenv (`source/.venv/Scripts/python`). On macOS or Linux, change that to `source/.venv/bin/python`.
- The independent reviewers are the same model family as the builder. Their value is separate context and a fresh read of the diff, not a different brain; the deterministic gate is the real backstop.

## Using it

```
/factory M3        # run plan task M3 through build -> QA/security/design review -> gate -> record
```

Run records accumulate in `docs/07-factory/runs/`.
