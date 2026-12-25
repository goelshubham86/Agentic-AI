"""Normalized JSON schemas shared by every AI provider."""

from __future__ import annotations

CATEGORIES = [
    "Work",
    "Personal",
    "Financial",
    "Banking",
    "Bills and Payments",
    "Insurance",
    "Healthcare",
    "Travel",
    "Shopping and Orders",
    "Receipts",
    "Security Alerts",
    "Government / Immigration",
    "Promotions",
    "Newsletters",
    "Social Notifications",
    "Other",
]

PRIORITIES = ["High", "Medium", "Low"]

EMAIL_CLASSIFICATION_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "message_id",
        "sender",
        "subject",
        "category",
        "priority",
        "importance_score",
        "summary",
        "requires_action",
        "action_deadline",
        "recommended_action",
        "unsubscribe_candidate",
        "confidence",
    ],
    "properties": {
        "message_id": {"type": "string", "minLength": 1},
        "sender": {"type": "string"},
        "subject": {"type": "string"},
        "category": {"type": "string", "enum": CATEGORIES},
        "priority": {"type": "string", "enum": PRIORITIES},
        "importance_score": {"type": "integer", "minimum": 1, "maximum": 10},
        "summary": {"type": "string", "minLength": 1},
        "requires_action": {"type": "boolean"},
        "action_deadline": {"type": ["string", "null"]},
        "recommended_action": {"type": "string"},
        "unsubscribe_candidate": {"type": "boolean"},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
    },
}

EMAIL_SUMMARY_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "overall_statistics",
        "important_emails",
        "work_summary",
        "financial_summary",
        "personal_summary",
        "cleanup_recommendations",
        "report_markdown",
    ],
    "properties": {
        "overall_statistics": {
            "type": "object",
            "required": [
                "total_unread",
                "important_messages",
                "work_emails",
                "financial_emails",
                "promotional_emails",
                "emails_requiring_action",
            ],
            "properties": {
                "total_unread": {"type": "integer"},
                "important_messages": {"type": "integer"},
                "work_emails": {"type": "integer"},
                "financial_emails": {"type": "integer"},
                "promotional_emails": {"type": "integer"},
                "emails_requiring_action": {"type": "integer"},
            },
        },
        "important_emails": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "message_id": {"type": "string"},
                    "sender": {"type": "string"},
                    "subject": {"type": "string"},
                    "summary": {"type": "string"},
                },
            },
        },
        "work_summary": {
            "type": "object",
            "properties": {
                "count": {"type": "integer"},
                "highlights": {"type": "string"},
            },
        },
        "financial_summary": {
            "type": "object",
            "properties": {
                "count": {"type": "integer"},
                "highlights": {"type": "string"},
            },
        },
        "personal_summary": {
            "type": "object",
            "properties": {
                "count": {"type": "integer"},
                "highlights": {"type": "string"},
            },
        },
        "cleanup_recommendations": {
            "type": "object",
            "properties": {
                "unsubscribe_candidates": {"type": "integer"},
                "notes": {"type": "string"},
            },
        },
        "report_markdown": {"type": "string"},
    },
}

SUBSCRIPTION_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "sender",
        "emails_last_30_days",
        "emails_last_90_days",
        "category",
        "recommendation",
        "reason",
        "confidence",
        "approval_required",
    ],
    "properties": {
        "sender": {"type": "string"},
        "emails_last_30_days": {"type": "integer"},
        "emails_last_90_days": {"type": "integer"},
        "category": {"type": "string"},
        "recommendation": {
            "type": "string",
            "enum": ["Unsubscribe", "Keep", "Review", "Ignore"],
        },
        "reason": {"type": "string"},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        "approval_required": {"type": "boolean"},
    },
}

STORAGE_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "message_id",
        "sender",
        "subject",
        "importance",
        "recommended_action",
        "reason",
        "protected_category",
        "estimated_recovery_bytes",
        "confidence",
    ],
    "properties": {
        "message_id": {"type": "string"},
        "sender": {"type": "string"},
        "subject": {"type": "string"},
        "importance": {"type": "string"},
        "recommended_action": {
            "type": "string",
            "enum": ["Keep", "Archive", "Trash", "Review"],
        },
        "reason": {"type": "string"},
        "protected_category": {"type": "boolean"},
        "estimated_recovery_bytes": {"type": "integer", "minimum": 0},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
    },
}

PROTECTED_CATEGORIES = {
    "Financial",
    "Banking",
    "Bills and Payments",
    "Insurance",
    "Healthcare",
    "Security Alerts",
    "Government / Immigration",
    "Work",
}

PROTECTED_KEYWORDS = [
    "tax",
    "w-2",
    "w2",
    "1099",
    "irs",
    "statement",
    "bank",
    "insurance",
    "medical",
    "health",
    "legal",
    "attorney",
    "uscis",
    "immigration",
    "passport",
    "visa",
    "security alert",
    "password",
    "2fa",
    "verification code",
]
