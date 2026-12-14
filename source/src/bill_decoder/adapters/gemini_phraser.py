"""AnswerPhraser adapter: a small model rewords code-computed facts (the guard checks it)."""

from __future__ import annotations

import hashlib
import time

from google import genai
from google.genai import types

from bill_decoder.adapters.gemini_errors import SDK_ERRORS, finish_reason, translate
from bill_decoder.domain.errors import ModelUnavailableError
from bill_decoder.ports import TrajectoryLog

PHRASING_MAX_TOKENS = 2000


class GeminiAnswerPhraser:
    """Calls the phrasing model with the versioned prompt; returns plain text."""

    def __init__(
        self,
        client: genai.Client,
        model: str,
        prompt: str,
        prompt_version: str,
        trajectory: TrajectoryLog,
    ) -> None:
        self._client = client
        self._model = model
        self._prompt_version = prompt_version
        self._trajectory = trajectory
        self._config = types.GenerateContentConfig(
            system_instruction=prompt, max_output_tokens=PHRASING_MAX_TOKENS
        )

    def phrase(self, question: str, facts_answer: str) -> str:
        """Reword ``facts_answer`` as an answer to ``question``."""
        started = time.monotonic()
        contents = f"QUESTION:\n{question}\n\nFACTS:\n{facts_answer}"
        try:
            response = self._client.models.generate_content(
                model=self._model, contents=contents, config=self._config
            )
        except SDK_ERRORS as error:
            self._record(question, facts_answer, None, f"error:{type(error).__name__}", started)
            raise translate(error) from error
        reason = finish_reason(response)
        text = (response.text or "").strip()
        self._record(question, facts_answer, text, str(reason), started)
        if reason != types.FinishReason.STOP or not text:
            raise ModelUnavailableError(f"phrasing stopped with {reason}")
        return text

    def _record(
        self, question: str, facts: str, text: str | None, outcome: str, started: float
    ) -> None:
        self._trajectory.record(
            {
                "kind": "phrasing",
                "model": self._model,
                "prompt_version": self._prompt_version,
                "question_sha256": hashlib.sha256(question.encode()).hexdigest(),
                "question_len": len(question),
                "facts": facts,
                "output": text,
                "outcome": outcome,
                "latency_s": round(time.monotonic() - started, 2),
                "params": {"max_output_tokens": PHRASING_MAX_TOKENS},
            }
        )
