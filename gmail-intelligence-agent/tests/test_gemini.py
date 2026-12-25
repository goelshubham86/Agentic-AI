from unittest.mock import MagicMock, patch

from ai.gemini_provider import GeminiProvider, gemini_response_schema
from ai.schemas import EMAIL_CLASSIFICATION_SCHEMA, EMAIL_SUMMARY_SCHEMA
from tests.conftest import SYNTHETIC_EMAIL
from tests.test_openai import CLASSIFICATION


def test_gemini_schema_strips_unsupported_fields():
    converted = gemini_response_schema(EMAIL_CLASSIFICATION_SCHEMA)
    assert "additionalProperties" not in converted
    assert converted["properties"]["action_deadline"]["nullable"] is True
    summary = gemini_response_schema(EMAIL_SUMMARY_SCHEMA)
    assert "additionalProperties" not in summary
    assert "items" in summary["properties"]["important_emails"]
    assert "properties" in summary["properties"]["work_summary"]


def test_gemini_requires_api_key():
    try:
        GeminiProvider(api_key="REPLACE_ME")
        assert False, "expected missing key failure"
    except ValueError as exc:
        assert "missing" in str(exc).lower()


@patch("ai.gemini_provider.genai.Client")
def test_gemini_classify_email(mock_client):
    instance = MagicMock()
    mock_client.return_value = instance
    instance.models.generate_content.return_value = MagicMock(text=__import__("json").dumps(CLASSIFICATION))

    provider = GeminiProvider(api_key="gem-test", retry_count=1)
    result = provider.classify_email(SYNTHETIC_EMAIL)
    assert result["message_id"] == "msg-123"
    assert result["priority"] == "High"
