from ai.schemas import PROTECTED_KEYWORDS, STORAGE_SCHEMA
from jsonschema import validate


def extract_attachment_sizes(message: dict) -> dict:
    parts = []

    def walk(part):
        if not part:
            return
        if part.get("filename"):
            parts.append({"filename": part["filename"], "size": (part.get("body") or {}).get("size") or 0})
        for child in part.get("parts") or []:
            walk(child)

    walk(message.get("payload"))
    attachment_bytes = sum(p["size"] for p in parts)
    return {
        "message_size_bytes": message.get("sizeEstimate") or 0,
        "attachment_sizes_bytes": [p["size"] for p in parts],
        "total_attachment_bytes": attachment_bytes,
        "estimated_recovery_bytes": attachment_bytes or message.get("sizeEstimate") or 0,
    }


def test_attachment_size_is_distinct_from_message_size():
    message = {
        "sizeEstimate": 12_000_000,
        "payload": {
            "parts": [
                {"filename": "scan.pdf", "body": {"size": 10_500_000}},
                {"filename": "", "body": {"size": 2000}},
            ]
        },
    }
    result = extract_attachment_sizes(message)
    assert result["message_size_bytes"] == 12_000_000
    assert result["total_attachment_bytes"] == 10_500_000
    assert result["estimated_recovery_bytes"] == 10_500_000


def test_protected_tax_document_keywords():
    subject = "2025 tax return W-2"
    assert any(word in subject.lower() for word in PROTECTED_KEYWORDS)


def test_storage_schema():
    validate(
        {
            "message_id": "abc",
            "sender": "news@example.com",
            "subject": "Old promo",
            "importance": "Low",
            "recommended_action": "Trash",
            "reason": "Old promotional mail with a large attachment.",
            "protected_category": False,
            "estimated_recovery_bytes": 15000000,
            "confidence": 0.9,
        },
        STORAGE_SCHEMA,
    )
