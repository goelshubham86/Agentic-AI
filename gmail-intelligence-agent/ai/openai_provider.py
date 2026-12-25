"""OpenAI implementation of the shared AI provider interface."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from jsonschema import validate
from openai import OpenAI

from ai.prompt_guard import sanitize_text, wrap_untrusted
from ai.provider_interface import AIProvider
from ai.schemas import (
    EMAIL_CLASSIFICATION_SCHEMA,
    EMAIL_SUMMARY_SCHEMA,
    STORAGE_SCHEMA,
    SUBSCRIPTION_SCHEMA,
)

PROMPTS_DIR = Path(__file__).resolve().parents[1] / "prompts"


def _load_prompt(name: str) -> str:
    return (PROMPTS_DIR / name).read_text(encoding="utf-8")


class OpenAIProvider(AIProvider):
    name = "openai"

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o-mini",
        temperature: float = 0.1,
        max_output_tokens: int = 2048,
        timeout: int = 60,
        retry_count: int = 3,
    ) -> None:
        if not api_key or api_key == "REPLACE_ME":
            raise ValueError("OpenAI API key is missing")
        self.model = model or "gpt-4o-mini"
        self.temperature = temperature
        self.max_output_tokens = max_output_tokens
        self.timeout = timeout
        self.retry_count = retry_count
        self.client = OpenAI(api_key=api_key, timeout=timeout)

    def classify_email(self, payload: dict[str, Any]) -> dict[str, Any]:
        result = self._complete_json(
            system=_load_prompt("email_classification.md"),
            user=wrap_untrusted("EMAIL", _safe_email(payload)),
            schema=EMAIL_CLASSIFICATION_SCHEMA,
            schema_name="email_classification",
        )
        result["message_id"] = payload.get("message_id", result.get("message_id"))
        result["sender"] = payload.get("sender", result.get("sender"))
        result["subject"] = payload.get("subject", result.get("subject"))
        return result

    def summarize_emails(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._complete_json(
            system=_load_prompt("email_summarization.md"),
            user=wrap_untrusted("CLASSIFICATIONS", payload),
            schema=EMAIL_SUMMARY_SCHEMA,
            schema_name="email_summary",
        )

    def detect_subscriptions(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._complete_json(
            system=_load_prompt("subscription_detection.md"),
            user=wrap_untrusted("SENDER_STATS", payload),
            schema=SUBSCRIPTION_SCHEMA,
            schema_name="subscription_recommendation",
        )

    def analyze_storage(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._complete_json(
            system=_load_prompt("storage_analysis.md"),
            user=wrap_untrusted("STORAGE_CANDIDATE", payload),
            schema=STORAGE_SCHEMA,
            schema_name="storage_recommendation",
        )

    def _complete_json(
        self,
        system: str,
        user: str,
        schema: dict[str, Any],
        schema_name: str,
    ) -> dict[str, Any]:
        last_error: Exception | None = None
        for attempt in range(1, self.retry_count + 1):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    temperature=self.temperature,
                    max_tokens=self.max_output_tokens,
                    response_format={"type": "json_object"},
                    messages=[
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                )
                content = response.choices[0].message.content or "{}"
                parsed = json.loads(content)
                validate(parsed, schema)
                return parsed
            except Exception as exc:  # noqa: BLE001 - retry then fail closed
                last_error = exc
                time.sleep(min(2**attempt, 8))
        raise RuntimeError(f"OpenAI request failed after retries: {last_error}") from last_error


def _safe_email(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "message_id": payload.get("message_id"),
        "sender": payload.get("sender"),
        "subject": payload.get("subject"),
        "received_at": payload.get("received_at"),
        "labels": payload.get("labels"),
        "list_unsubscribe": payload.get("list_unsubscribe"),
        "body": sanitize_text(str(payload.get("body") or payload.get("snippet") or "")),
    }
