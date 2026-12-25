"""Firestore persistence for the approval screen and later mailbox features."""

from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from typing import Any

ACTIONABLE = {"unsubscribe", "archive", "trash"}
ALLOWED_ACTIONS = {
    "intelligence": {"keep", "review", "archive", "trash", "unsubscribe"},
    "subscription": {"unsubscribe", "keep", "review", "ignore"},
    "storage": {"keep", "archive", "trash", "review"},
}
EXCLUSIVE_ACTIONS = {"keep", "review", "ignore"}
MAILBOX_ACTIONS = {"archive", "trash"}


def parse_actions(value: Any) -> list[str]:
    if isinstance(value, (list, tuple, set)):
        raw = [str(item) for item in value]
    else:
        raw = str(value or "").split(",")
    actions = []
    for item in raw:
        action = item.strip().lower()
        if action and action not in actions:
            actions.append(action)
    return actions


def normalize_chosen_actions(kind: str, recommended: str, action: Any = "", actions: Any = None) -> list[str]:
    chosen = parse_actions(actions if actions else action) or parse_actions(recommended) or ["review"]
    allowed = set(ALLOWED_ACTIONS.get(kind, set()))
    allowed.update(parse_actions(recommended))
    unknown = [item for item in chosen if item not in allowed]
    if unknown:
        raise ValueError("action is not allowed for this item")
    if len(set(chosen) & MAILBOX_ACTIONS) > 1:
        raise ValueError("choose archive or trash, not both")
    if set(chosen) & EXCLUSIVE_ACTIONS and len(chosen) > 1:
        raise ValueError("keep, review, or ignore cannot be combined with another action")
    return chosen


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sender_email(value: str) -> str:
    text = str(value or "").strip()
    match = re.search(r"<([^>]+)>", text)
    return (match.group(1) if match else text).strip().lower()


def gmail_message_link(message_id: str) -> str:
    return f"https://mail.google.com/mail/u/0/#all/{message_id}" if message_id else ""


def gmail_sender_link(sender: str) -> str:
    email = sender_email(sender)
    if not email:
        return ""
    from urllib.parse import quote

    return f"https://mail.google.com/mail/u/0/#search/{quote('from:' + email)}"


def normalize_action(value: str, unsubscribe_candidate: bool = False) -> str:
    text = str(value or "").strip().lower()
    if unsubscribe_candidate or "unsub" in text:
        return "unsubscribe"
    if "trash" in text or "delete" in text:
        return "trash"
    if "archive" in text:
        return "archive"
    if text in ACTIONABLE:
        return text
    return text or "review"


def recommendation_id(kind: str, target_id: str) -> str:
    digest = hashlib.sha256(f"{kind}:{target_id}".encode("utf-8")).hexdigest()[:24]
    return f"{kind}_{digest}"


class ApprovalStore:
    def __init__(
        self,
        project_id: str,
        mailbox_id: str,
        database: str = "(default)",
        client: Any | None = None,
    ) -> None:
        self.project_id = project_id
        self.mailbox_id = mailbox_id or "default"
        self.database = database or "(default)"
        self._client = client

    @property
    def client(self) -> Any:
        if self._client is None:
            from google.cloud import firestore

            self._client = firestore.Client(project=self.project_id, database=self.database)
        return self._client

    def mailbox_ref(self) -> Any:
        return self.client.collection("mailboxes").document(self.mailbox_id)

    def recommendations_ref(self) -> Any:
        return self.mailbox_ref().collection("recommendations")

    def approvals_ref(self) -> Any:
        return self.mailbox_ref().collection("approvals")

    def executions_ref(self) -> Any:
        return self.mailbox_ref().collection("executions")

    def settings_ref(self) -> Any:
        return self.mailbox_ref().collection("settings").document("app")

    def upsert_recommendation(self, item: dict[str, Any]) -> None:
        doc_id = item["id"]
        doc = self.recommendations_ref().document(doc_id)
        payload = {**item, "updated_at": utc_now()}
        snap = doc.get()
        if snap.exists:
            existing = snap.to_dict() or {}
            if existing.get("decision") in {"approve", "reject"}:
                payload["decision"] = existing["decision"]
                payload["status"] = existing.get("status") or "decided"
                if existing.get("chosen_action"):
                    payload["chosen_action"] = existing["chosen_action"]
                if existing.get("chosen_actions"):
                    payload["chosen_actions"] = existing["chosen_actions"]
        doc.set(payload, merge=True)

    def list_recommendations(
        self,
        kind: str | None = None,
        actionable_only: bool = True,
        status: str | None = None,
    ) -> list[dict[str, Any]]:
        rows = []
        for snap in self.recommendations_ref().stream():
            item = snap.to_dict() or {}
            item["id"] = snap.id
            if kind and item.get("kind") != kind:
                continue
            if actionable_only and str(item.get("action") or "").lower() not in ACTIONABLE:
                continue
            decided = str(item.get("decision") or "") in {"approve", "reject"}
            if status == "pending" and decided:
                continue
            if status == "decided" and not decided:
                continue
            rows.append(item)
        rows.sort(key=lambda row: str(row.get("updated_at") or ""), reverse=True)
        return rows

    def record_decision(
        self,
        recommendation_id: str,
        decision: str,
        reason: str = "",
        action: str = "",
        actions: list[str] | None = None,
    ) -> dict[str, Any]:
        if decision not in {"approve", "reject"}:
            raise ValueError("decision must be approve or reject")
        snap = self.recommendations_ref().document(recommendation_id).get()
        if not snap.exists:
            raise KeyError(recommendation_id)
        item = snap.to_dict() or {}
        recommended = str(item.get("action") or "review")
        chosen_actions = normalize_chosen_actions(str(item.get("kind") or ""), recommended, action, actions)
        chosen = ", ".join(chosen_actions)
        approval = {
            "id": recommendation_id,
            "recommendation_id": recommendation_id,
            "kind": item.get("kind"),
            "target_type": item.get("target_type"),
            "target_id": item.get("target_id"),
            "recommended_action": recommended,
            "chosen_action": chosen,
            "chosen_actions": chosen_actions,
            "decision": decision,
            "reason": reason,
            "approval_source": "approval_screen",
            "approved_at": utc_now(),
            "execution_status": "pending",
            "dry_run": True,
            "gmail_link": item.get("gmail_link") or "",
            "sender": item.get("sender") or "",
            "subject": item.get("subject") or "",
        }
        self.approvals_ref().document(recommendation_id).set(approval, merge=True)
        self.recommendations_ref().document(recommendation_id).set(
            {
                "decision": decision,
                "chosen_action": chosen,
                "chosen_actions": chosen_actions,
                "status": "decided",
                "updated_at": utc_now(),
            },
            merge=True,
        )
        return approval

    def write_execution(self, execution: dict[str, Any]) -> None:
        execution_id = execution["execution_id"]
        self.executions_ref().document(execution_id).set({**execution, "updated_at": utc_now()}, merge=True)

    def ensure_settings(self) -> None:
        self.settings_ref().set(
            {
                "dry_run": True,
                "operating_mode": "recommendation_only",
                "updated_at": utc_now(),
            },
            merge=True,
        )
