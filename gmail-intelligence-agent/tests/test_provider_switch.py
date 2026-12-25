from unittest.mock import patch

from ai.provider_factory import ConfigurationError, create_provider
from tests.conftest import make_settings


@patch("ai.provider_factory.OpenAIProvider")
def test_selects_openai(mock_openai):
    mock_openai.return_value.name = "openai"
    provider = create_provider(make_settings(ai_provider="openai"))
    assert provider.name == "openai"
    mock_openai.assert_called_once()


@patch("ai.provider_factory.GeminiProvider")
def test_selects_gemini(mock_gemini):
    mock_gemini.return_value.name = "gemini"
    provider = create_provider(make_settings(ai_provider="gemini"))
    assert provider.name == "gemini"


def test_missing_openai_key_does_not_fallback():
    try:
        create_provider(make_settings(ai_provider="openai", openai_api_key=""))
        assert False, "expected configuration error"
    except ConfigurationError as exc:
        assert "Refusing to switch providers" in str(exc)


def test_invalid_provider():
    try:
        create_provider(make_settings(ai_provider="anthropic"))
        assert False, "expected configuration error"
    except ConfigurationError:
        pass
