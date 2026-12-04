# 0007. Models: Gemini 3.5 Flash for extraction, Gemini 3.5 Flash-Lite for phrasing (allow-list)

- Status: Accepted
- Date: 2026-12-04
- Supersedes: [0002](0002-model-choice.md)

## Context
The challenge checklist allows the code to call only these models: Claude Haiku 4.5, gemini-3.5-flash, Gemini 3.5 Flash-Lite, gemini-3.1-flash, Gemini 3.1 Flash-Lite, GPT-4.1 mini, GPT-5 mini. Calling any other model sets AI engineering (15 points) to 0. ADR 0002 picked `claude-opus-5-5` and `claude-haiku-5-5`, and neither is on the list. There is also no Anthropic API key for this entry, while a Google AI Studio key is free.

Model facts were checked against the Gemini API docs on 2026-12-04:
- `gemini-3.5-flash` is deprecated in AI Studio, and API requests to it are automatically served by `gemini-3.6-flash`.
- `gemini-3.5-flash-lite` and `gemini-3.1-flash-lite` are stable.
- There is no `gemini-3.1-flash` text model.
- All three are free of charge on the free tier, which may use the content to improve Google's products.

## Decision
- **Extraction:** `gemini-3.5-flash`. It's the strongest document reader on the allow-list. The image is sent inline, `media_resolution` is HIGH for small print, `thinking_level` is HIGH, and the output is JSON constrained by `response_json_schema` = the `BillEvidence` schema, which Pydantic also validates in code. A schema-invalid or truncated output is retried once.
- **Phrasing:** `gemini-3.5-flash-lite`, plain text, unchanged otherwise: the number-grounding guard and the template fallback still apply.
- Sampling parameters (`temperature`, `top_p`, `top_k`) stay at their defaults, as Google recommends for Gemini 3.x. Determinism comes from the evidence cache plus code-side interpretation, as before.
- **Enforced allow-list:** `Settings` rejects any `EXTRACTION_MODEL` or `PHRASING_MODEL` outside the Gemini entries of the list, so a typo or an `.env` override fails at start-up instead of silently costing the score. Tests cover this.
- **Single provider:** the Claude adapters and the `anthropic` dependency are removed. Only allow-listed model IDs appear in the code.
- **Free-tier rate limits:** the SDK retries 429/5xx up to 5 attempts with exponential backoff (4 s to 60 s), and `MAX_CONCURRENCY` defaults to 2. The cache means each bill is read once per prompt version and model.
- The trajectory records both the requested `model` and the `served_by` model version, so the auto-routing to 3.6 is visible rather than hidden.

## Options considered
- **Claude Haiku 4.5:** allowed, and the adapter pattern fits. Rejected: it needs a paid Anthropic key we don't have, and it's a weaker document reader than Gemini 3.5 Flash.
- **`gemini-3.5-flash-lite` for extraction:** stable and not routed. It's the fallback, a one-line `.env` change, if the routed 3.5 Flash misbehaves or the golden eval shows it is no better.
- **GPT-4.1 mini / GPT-5 mini:** allowed, but they need a paid OpenAI key.

## Consequences
- Running costs $0 on the free tier. The judges run it with their own key from `.env.example`.
- **Privacy:** free-tier content may be used by Google to improve its products. The challenge bills already have their PII grey-boxed. The README tells users not to upload real personal bills to the app when it runs on a free key.
- The golden eval has to be rerun on Gemini before we trust accuracy figures.
- The cache namespace includes the model, so earlier evidence (there was none) can't be mixed in.
