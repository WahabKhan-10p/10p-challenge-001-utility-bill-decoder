# 0002. Models: claude-opus-5-5 for extraction, claude-haiku-5-5 for phrasing

- Status: Superseded by [0007](0007-gemini-allowed-models.md) (these models are not on the challenge allow-list)
- Date: 2026-12-04

## Context
Extraction is the scored, hardest part: small text, tilted photos, Urdu notes, grey boxes. Answer phrasing is easy, because the numbers are already computed. Model IDs and prices were checked with the `claude-api` skill on 2026-12-04 (Opus 5.5 $4/$20 per MTok, Haiku 5.5 $0.10/$0.50).

## Decision
- Extraction: `claude-opus-5-5`, structured output (`output_config.format` with the BillEvidence JSON schema), `effort: high`.
- Phrasing: `claude-haiku-5-5`, `effort: low`, plain text, with a number-grounding guard and a template fallback.
- No `temperature`/`top_p`: current models reject them with a 400. Determinism comes from the evidence cache plus code-side interpretation.
- Forced `tool_choice` returns a 400 on Opus 5.5, so we use structured outputs, not a forced tool.
- Both model IDs are settings (`EXTRACTION_MODEL`, `PHRASING_MODEL`) and are listed in the README AI usage section.

## Options considered
- Fable 5.2: stronger, but 2x the price and slower. Revisit if the golden eval shows reading errors that Opus can't fix.
- Sonnet 5.5 for extraction: cheaper, but the scored part deserves the strongest affordable model.

## Consequences
A cold 10-bill run costs about $1; cached runs are free. The template fallback means Haiku outages never block the CSV.
