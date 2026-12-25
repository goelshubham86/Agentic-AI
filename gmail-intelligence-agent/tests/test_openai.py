from unittest.mock import MagicMock, patch

from ai.openai_provider import OpenAIProvider
from tests.conftest import SYNTHETIC_EMAIL


CLASSIFICATION = {
    "message_id": "msg-123",
    "sender": "billing@example.com",
    "subject": "Invoice reminder",
    "category": "Financial",
    "priority": "High",
    "importance_score": 9,
    "summary": "Upcoming invoice payment reminder.",
    "requires_action": True,
    "action_deadline": None,
    "recommended_action": "Review",
    "unsubscribe_candidate": False,
    "confidence": 0.98,
}


def test_openai_requires_api_key():
    try:
        OpenAIProvider(api_key="")
        assert False, "expected missing key failure"
    except ValueError as exc:
        assert "missing" in str(exc).lower()


@patch("ai.openai_provider.OpenAI")
def test_openai_classify_email(mock_client):
    instance = MagicMock()
    mock_client.return_value = instance
    completion = MagicMock()
    completion.choices = [MagicMock(message=MagicMock(content=__import__("json").dumps(CLASSIFICATION)))]
    instance.chat.completions.create.return_value = completion

    provider = OpenAIProvider(api_key="sk-test", retry_count=1)
    result = provider.classify_email(SYNTHETIC_EMAIL)
    assert result["category"] == "Financial"
    assert result["unsubscribe_candidate"] is False
    instance.chat.completions.create.assert_called_once()
