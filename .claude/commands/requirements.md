---
description: Phase 1. Turn the Challenge 001 brief into testable requirements (pro business analyst)
argument-hint: [optional focus or extra notes]
---
Act as a senior business analyst. Use the `requirements-writing`, `ask-questions-if-underspecified`, `pk-bill-domain`, `level1-extraction`, `level2-answering`, `challenge-submission` and `appsec-vapt` skills.

Input: @docs/00-brief/brief.md (the transcribed guide; the original is `Challenge - 001/AI App Challenge — Participant Guide.docx`)
Extra notes from the user: $ARGUMENTS

The brief is precise, and the scoring is about **exact Level 1 fields, correct grounded Level 2 numbers, a working app and a reproducible submission**. Requirements must trace to that rubric, not to generic product ideas.

Steps:
1. List the ambiguities that change the scored output. Start with the open questions in the `level1-extraction` skill (summary-only charge breakdowns, subsidy sign, multi-meter rows, which total is total_charges) and the "settle in /requirements" items in `level2-answering` (whether the current month counts in the 12, the Q10 estimation method, the Q8 definition of "paid"). For each, propose a default with its rationale. Ask the user only about the ones you can't settle from the brief and the training bills (at most 5).
2. Write `docs/01-requirements/requirements.md`:
   - Problem, goals and the **assessment criteria table** (from brief §9) with how each will be evidenced.
   - Functional requirements in EARS form (FR-xx, MoSCoW, acceptance criteria) for: batch CSV generation, Level 1 extraction, Level 2 answering (one FR per Q1–Q12, plus free-form questions), app upload and display, app Q&A, the app's generate button or command, error handling (unreadable image, missing key, model error), and trajectory logging.
   - Field table: the 18 Level 1 fields with their exact rules and a worked example from KESC_0008.
   - Decision log for each interpretation question (decision, rationale, README limitation text).
   - NFRs: accuracy targets on the golden set, zero invented values, no empty CSV cells, reproducibility (pinned deps, cached extraction), cost per full run, runtime per bill, privacy (no PII in outputs or logs), disclosure matching the code.
   - **Security NFRs (SEC-xx)** from the `appsec-vapt` non-negotiable controls: upload validation, batch folder allow-list, LLM injection and output handling, secrets, generic errors, PII-free logs, rate limits and spend caps, HTTP headers, supply chain. Each has a measurable acceptance criterion and a target of "no High/Critical findings in /security-audit".
   - MVP cut for one person by **Sat night**: the batch CSV pipeline first, then a minimal app on the same core; stretch goals after that.
   - Out of scope.
3. Run the requirements-writing quality checks and fix any defects.
4. Summarise the MVP, the decisions and the open questions for approval. Don't start architecture.
