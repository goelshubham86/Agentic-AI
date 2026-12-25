"""Google Gemini implementation of the shared AI provider interface."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from google import genai
from google.genai import types
from jsonschema import validate

from ai.prompt_guard import sanitize_text, wrap_untrusted
from ai.provider_interface import AIProvider
from ai.schemas import (
    EMAIL_CLASSIFICATION_SCHEMA,
    EMAIL_SUMMARY_SCHEMA,
    STORAGE_SCHEMA,
    SUBSCRIPTION_SCHEMA,
)

PROMPTS_DIR = Path(__file__).resolve().parents[1] / "prompts"
_GEMINI_UNSUPPORTED_SCHEMA_KEYS = {
    "additionalProperties",
    "minLength",
    "maxLength",
    "minimum",
    "maximum",
    "exclusiveMinimum",
    "exclusiveMaximum",
}


def gemini_response_schema(schema: Any) -> Any:
    """Convert JSON Schema into the subset accepted by the Gemini Schema model."""
    if isinstance(schema, list):
        return [gemini_response_schema(item) for item in schema]
    if not isinstance(schema, dict):
        return schema

    converted: dict[str, Any] = {}
    for key, value in schema.items():
        if key in _GEMINI_UNSUPPORTED_SCHEMA_KEYS:
            continue
        if key == "type" and isinstance(value, list):
            non_null = [item for item in value if item != "null"]
            converted["type"] = non_null[0] if non_null else "string"
            if "null" in value:
                converted["nullable"] = True
            continue
        converted[key] = gemini_response_schema(value)
    if converted.get("type") == "array" and "items" not in converted:
        converted["items"] = {"type": "object", "properties": {}}
    if converted.get("type") == "object" and "properties" not in converted:
        converted["properties"] = {}
    return converted


def _load_prompt(name: str) -> str:
    return (PROMPTS_DIR / name).read_text(encoding="utf-8")


class GeminiProvider(AIProvider):
    name = "gemini"

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-2.0-flash",
        temperature: float = 0.1,
        max_output_tokens: int = 2048,
        timeout: int = 60,
        retry_count: int = 3,
    ) -> None:
        if not api_key or api_key == "REPLACE_ME":
            raise ValueError("Gemini API key is missing")
        self.model = model or "gemini-2.0-flash"
        self.temperature = temperature
        self.max_output_tokens = max_output_tokens
        self.timeout = timeout
        self.retry_count = retry_count
        self.client = genai.Client(api_key=api_key)

    def classify_email(self, payload: dict[str, Any]) -> dict[str, Any]:
        result = self._complete_json(
            system=_load_prompt("email_classification.md"),
            user=wrap_untrusted("EMAIL", _safe_email(payload)),
            schema=EMAIL_CLASSIFICATION_SCHEMA,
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
        )

    def detect_subscriptions(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._complete_json(
            system=_load_prompt("subscription_detection.md"),
            user=wrap_untrusted("SENDER_STATS", payload),
            schema=SUBSCRIPTION_SCHEMA,
        )

    def analyze_storage(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._complete_json(
            system=_load_prompt("storage_analysis.md"),
            user=wrap_untrusted("STORAGE_CANDIDATE", payload),
            schema=STORAGE_SCHEMA,
        )

    def _complete_json(
        self,
        system: str,
        user: str,
        schema: dict[str, Any],
    ) -> dict[str, Any]:
        last_error: Exception | None = None
        for attempt in range(1, self.retry_count + 1):
            try:
                response = self.client.models.generate_content(
                    model=self.model,
                    contents=user,
                    config=types.GenerateContentConfig(
                        system_instruction=system,
                        temperature=self.temperature,
                        max_output_tokens=self.max_output_tokens,
                        response_mime_type="application/json",
                        response_schema=gemini_response_schema(schema),
                    ),
                )
                parsed = json.loads(response.text or "{}")
                validate(parsed, schema)
                return parsed
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                time.sleep(min(2**attempt, 8))
        raise RuntimeError(f"Gemini request failed after retries: {last_error}") from last_error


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
