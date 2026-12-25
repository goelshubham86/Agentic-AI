"""Copy Cloud SQL recommendations into Firestore for the approval screen."""

from __future__ import annotations

from typing import Any

from db import Database
from firestore_store import (
    ApprovalStore,
    gmail_message_link,
    gmail_sender_link,
    normalize_action,
    recommendation_id,
)


def sync_job_recommendations(database: Database, store: ApprovalStore, job: str, execution_id: str) -> int:
    if job == "intelligence":
        items = [_intelligence_item(row) for row in database.list_intelligence_recommendations()]
    elif job == "subscriptions":
        items = [_subscription_item(row) for row in database.list_subscription_recommendations()]
    elif job == "storage":
        items = [_storage_item(row) for row in database.list_storage_recommendations()]
    else:
        items = []
    for item in items:
        item["execution_id"] = execution_id
        store.upsert_recommendation(item)
    store.write_execution(
        {
            "execution_id": execution_id,
            "job": job,
            "synced_recommendations": len(items),
        }
    )
    store.ensure_settings()
    return len(items)


def sync_all_recommendations(database: Database, store: ApprovalStore, execution_id: str = "backfill") -> dict[str, int]:
    counts = {}
    for job in ("intelligence", "subscriptions", "storage"):
        counts[job] = sync_job_recommendations(database, store, job, execution_id)
    return counts


def _intelligence_item(row: dict[str, Any]) -> dict[str, Any]:
    message_id = str(row.get("message_id") or "")
    action = normalize_action(str(row.get("recommended_action") or ""), bool(row.get("unsubscribe_candidate")))
    return {
        "id": recommendation_id("intelligence", message_id),
        "kind": "intelligence",
        "target_type": "message",
        "target_id": message_id,
        "sender": row.get("sender") or "",
        "subject": row.get("subject") or "",
        "category": row.get("category") or "",
        "action": action,
        "reason": row.get("summary") or "",
        "gmail_link": gmail_message_link(message_id),
        "status": "pending",
    }


def _subscription_item(row: dict[str, Any]) -> dict[str, Any]:
    sender = str(row.get("sender") or "")
    action = normalize_action(str(row.get("recommendation") or ""))
    return {
        "id": recommendation_id("subscription", sender.lower()),
        "kind": "subscription",
        "target_type": "sender",
        "target_id": sender,
        "sender": sender,
        "subject": "",
        "category": row.get("category") or "",
        "action": action,
        "reason": row.get("reason") or "",
        "gmail_link": gmail_sender_link(sender),
        "emails_last_30_days": row.get("emails_last_30_days") or 0,
        "emails_last_90_days": row.get("emails_last_90_days") or 0,
        "status": "pending",
    }


def _storage_item(row: dict[str, Any]) -> dict[str, Any]:
    message_id = str(row.get("message_id") or "")
    action = normalize_action(str(row.get("recommended_action") or ""))
    if row.get("protected_category"):
        action = "keep"
    return {
        "id": recommendation_id("storage", message_id),
        "kind": "storage",
        "target_type": "message",
        "target_id": message_id,
        "sender": row.get("sender") or "",
        "subject": row.get("subject") or "",
        "category": "Storage",
        "action": action,
        "reason": row.get("reason") or "",
        "gmail_link": gmail_message_link(message_id),
        "status": "pending",
    }
