"""Select an AI provider from configuration. Never silently switch providers."""

from __future__ import annotations

from typing import Any

from ai.gemini_provider import GeminiProvider
from ai.openai_provider import OpenAIProvider
from ai.provider_interface import AIProvider


class ConfigurationError(RuntimeError):
    """Raised when provider configuration is invalid or credentials are missing."""


def create_provider(settings: Any) -> AIProvider:
    provider = (settings.ai_provider or "").strip().lower()
    common = {
        "temperature": settings.ai_temperature,
        "max_output_tokens": settings.ai_max_output_tokens,
        "timeout": settings.ai_request_timeout,
        "retry_count": settings.ai_retry_count,
    }

    if provider == "openai":
        if not settings.openai_api_key or settings.openai_api_key == "REPLACE_ME":
            raise ConfigurationError(
                "AI_PROVIDER=openai but OPENAI_API_KEY is missing. Refusing to switch providers."
            )
        return OpenAIProvider(
            api_key=settings.openai_api_key,
            model=settings.ai_model or "gpt-4o-mini",
            **common,
        )

    if provider == "gemini":
        if not settings.gemini_api_key or settings.gemini_api_key == "REPLACE_ME":
            raise ConfigurationError(
                "AI_PROVIDER=gemini but GEMINI_API_KEY is missing. Refusing to switch providers."
            )
        return GeminiProvider(
            api_key=settings.gemini_api_key,
            model=settings.ai_model or "gemini-2.0-flash",
            **common,
        )

    raise ConfigurationError("AI_PROVIDER must be 'openai' or 'gemini'")
