from approval_sync import sync_job_recommendations
from firestore_store import ApprovalStore, normalize_action, recommendation_id


class FakeSnap:
    def __init__(self, doc_id, data):
        self.id = doc_id
        self._data = data
        self.exists = data is not None

    def to_dict(self):
        return dict(self._data or {})


class FakeDoc:
    def __init__(self, store, doc_id):
        self.store = store
        self.doc_id = doc_id

    def set(self, data, merge=False):
        current = self.store.get(self.doc_id, {}) if merge else {}
        current.update(data)
        self.store[self.doc_id] = current

    def get(self):
        return FakeSnap(self.doc_id, self.store.get(self.doc_id))


class FakeCollection:
    def __init__(self):
        self.docs = {}

    def document(self, doc_id):
        return FakeDoc(self.docs, doc_id)

    def stream(self):
        return [FakeSnap(doc_id, data) for doc_id, data in self.docs.items()]


class FakeMailbox:
    def __init__(self):
        self.collections = {
            "recommendations": FakeCollection(),
            "approvals": FakeCollection(),
            "executions": FakeCollection(),
            "settings": FakeCollection(),
        }

    def collection(self, name):
        return self.collections[name]


class FakeClient:
    def __init__(self):
        self.mailbox = FakeMailbox()

    def collection(self, name):
        assert name == "mailboxes"
        return self

    def document(self, doc_id):
        return self.mailbox


class FakeDatabase:
    def list_intelligence_recommendations(self, limit=200):
        return [
            {
                "message_id": "abc123",
                "sender": "Deals <deals@example.com>",
                "subject": "Sale",
                "category": "Promotions",
                "recommended_action": "Archive",
                "unsubscribe_candidate": True,
                "summary": "Promotional sale.",
            }
        ]

    def list_subscription_recommendations(self, limit=200):
        return [
            {
                "sender": "Deals <deals@example.com>",
                "emails_last_30_days": 4,
                "emails_last_90_days": 9,
                "category": "Marketing",
                "recommendation": "Review",
                "reason": "Promotional sender without a List-Unsubscribe header.",
            }
        ]

    def list_storage_recommendations(self, limit=200):
        return []


def test_normalize_action_maps_cleanup_candidates():
    assert normalize_action("Unsubscribe") == "unsubscribe"
    assert normalize_action("Archive this") == "archive"
    assert normalize_action("Review", unsubscribe_candidate=True) == "unsubscribe"


def test_sync_and_decision_are_recorded_without_mailbox_changes():
    store = ApprovalStore("project", "shubham007", client=FakeClient())
    count = sync_job_recommendations(FakeDatabase(), store, "intelligence", "exec-1")
    assert count == 1
    items = store.list_recommendations(kind="intelligence", actionable_only=True)
    assert len(items) == 1
    assert items[0]["gmail_link"].endswith("/abc123")
    approval = store.record_decision(items[0]["id"], "approve")
    assert approval["decision"] == "approve"
    assert approval["dry_run"] is True
    assert approval["execution_status"] == "pending"
    assert recommendation_id("intelligence", "abc123") == items[0]["id"]


def test_subscription_review_items_are_listed_by_default():
    store = ApprovalStore("project", "shubham007", client=FakeClient())
    count = sync_job_recommendations(FakeDatabase(), store, "subscriptions", "exec-2")
    assert count == 1
    hidden = store.list_recommendations(kind="subscription", actionable_only=True)
    visible = store.list_recommendations(kind="subscription", actionable_only=False)
    assert hidden == []
    assert len(visible) == 1
    assert visible[0]["action"] == "review"


def test_bulk_decisions_are_recorded_without_mailbox_changes():
    store = ApprovalStore("project", "shubham007", client=FakeClient())
    sync_job_recommendations(FakeDatabase(), store, "intelligence", "exec-1")
    sync_job_recommendations(FakeDatabase(), store, "subscriptions", "exec-2")
    items = store.list_recommendations(actionable_only=False)
    approvals = [store.record_decision(item["id"], "approve") for item in items]
    assert len(approvals) == 2
    assert all(approval["dry_run"] is True for approval in approvals)
    assert all(approval["decision"] == "approve" for approval in approvals)


def test_decided_items_leave_pending_and_survive_resync():
    store = ApprovalStore("project", "shubham007", client=FakeClient())
    sync_job_recommendations(FakeDatabase(), store, "intelligence", "exec-1")
    item = store.list_recommendations(kind="intelligence", status="pending")[0]
    store.record_decision(item["id"], "approve")
    assert store.list_recommendations(kind="intelligence", status="pending") == []
    decided = store.list_recommendations(kind="intelligence", status="decided")
    assert len(decided) == 1
    assert decided[0]["decision"] == "approve"
    sync_job_recommendations(FakeDatabase(), store, "intelligence", "exec-3")
    still_decided = store.list_recommendations(kind="intelligence", status="decided")
    assert len(still_decided) == 1
    assert still_decided[0]["decision"] == "approve"


def test_user_can_override_recommended_action():
    store = ApprovalStore("project", "shubham007", client=FakeClient())
    sync_job_recommendations(FakeDatabase(), store, "subscriptions", "exec-2")
    item = store.list_recommendations(kind="subscription", actionable_only=False)[0]
    approval = store.record_decision(item["id"], "approve", action="unsubscribe")
    assert approval["recommended_action"] == "review"
    assert approval["chosen_action"] == "unsubscribe"
    decided = store.list_recommendations(kind="subscription", actionable_only=False, status="decided")[0]
    assert decided["action"] == "review"
    assert decided["chosen_action"] == "unsubscribe"


def test_unsubscribe_and_trash_can_be_chosen_together():
    store = ApprovalStore("project", "shubham007", client=FakeClient())
    sync_job_recommendations(FakeDatabase(), store, "intelligence", "exec-1")
    item = store.list_recommendations(kind="intelligence")[0]
    approval = store.record_decision(item["id"], "approve", actions=["unsubscribe", "trash"])
    assert approval["chosen_actions"] == ["unsubscribe", "trash"]
    assert approval["chosen_action"] == "unsubscribe, trash"
    assert approval["dry_run"] is True


def test_paginate_limits_rows_and_keeps_total():
    from main import _paginate

    rows = [{"id": str(index)} for index in range(45)]
    first = _paginate(rows, page=1, page_size=20)
    second = _paginate(rows, page=2, page_size=20)
    assert first["total"] == 45
    assert first["pages"] == 3
    assert len(first["items"]) == 20
    assert len(second["items"]) == 20
    assert first["items"][0]["id"] == "0"
    assert second["items"][0]["id"] == "20"
