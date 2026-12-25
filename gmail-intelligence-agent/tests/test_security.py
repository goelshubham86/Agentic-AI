from pathlib import Path

from auth import candidate_audiences, verify_webhook_secret
from ai.schemas import SUBSCRIPTION_SCHEMA
from jsonschema import validate

ROOT = Path(__file__).resolve().parents[1]


def test_webhook_secret_required():
    assert verify_webhook_secret({"x-webhook-secret": "abc"}, "abc")
    assert not verify_webhook_secret({"x-webhook-secret": "nope"}, "abc")
    assert not verify_webhook_secret({}, "abc")


def test_candidate_audiences_include_http_and_https():
    audiences = candidate_audiences("https://controller.example.run.app/")
    assert "https://controller.example.run.app" in audiences
    assert "http://controller.example.run.app" in audiences


def test_subscription_recommendations_require_approval():
    validate(
        {
            "sender": "offers@example.com",
            "emails_last_30_days": 18,
            "emails_last_90_days": 47,
            "category": "Promotional",
            "recommendation": "Unsubscribe",
            "reason": "Frequent promotional emails.",
            "confidence": 0.96,
            "approval_required": True,
        },
        SUBSCRIPTION_SCHEMA,
    )


def test_repo_does_not_contain_live_secrets():
    forbidden_files = [".env", "terraform.tfstate"]
    for name in forbidden_files:
        assert not (ROOT / name).exists()

    text_blobs = []
    skip_parts = {".terraform", ".venv", ".pytest_cache", "__pycache__"}
    for path in ROOT.rglob("*"):
        if path.is_file() and path.suffix in {".tf", ".py", ".md", ".json", ".yml", ".example", ".sh"}:
            if skip_parts.intersection(path.parts) or path.name == "test_security.py":
                continue
            text_blobs.append(path.read_text(encoding="utf-8", errors="ignore"))
    joined = "\n".join(text_blobs)
    assert "sk-live-" not in joined
    assert "BEGIN PRIVATE KEY" not in joined


def test_approval_workflow_defaults_to_dry_run():
    workflow = (ROOT / "workflows" / "gmail_approval_cleanup.json").read_text(encoding="utf-8")
    assert "DRY_RUN" in workflow
    assert "recommendation_only" in workflow
    assert "Permanent deletion is not implemented" in workflow
    assert "VALUES ('approval_workflow', 'n8n', 'workflow', $1, 'review', 'completed', TRUE, $2::jsonb)" in workflow
    assert "$('Validate webhook secret').first().json.execution_id, 'review'" not in workflow


def test_intelligence_workflow_does_not_mark_read():
    workflow = (ROOT / "workflows" / "gmail_email_intelligence.json").read_text(encoding="utf-8")
    assert "is:unread -in:spam -in:trash" in workflow
    assert "mark_as_read" in workflow
    assert '"operation": "markAsRead"' not in workflow


def test_intelligence_workflow_classifies_every_fetched_message_before_one_report():
    import json

    workflow = json.loads((ROOT / "workflows" / "gmail_email_intelligence.json").read_text(encoding="utf-8"))
    names = {node["name"] for node in workflow["nodes"]}
    assert "Pagination and Batching" not in names
    assert workflow["connections"]["Gmail - Fetch Unread Messages"]["main"][0][0]["node"] == "Extract Metadata"
    assert workflow["connections"]["Store Results"]["main"][0][0]["node"] == "Aggregate Categories"
    assert workflow["connections"]["Generate Summary"]["main"][0][0]["node"] == "Send Gmail Report"
    extract = next(node for node in workflow["nodes"] if node["name"] == "Extract Metadata")
    assert "m.From" in extract["parameters"]["jsCode"]
    assert "m.Subject" in extract["parameters"]["jsCode"]
    duplicate = next(node for node in workflow["nodes"] if node["name"] == "Check Duplicate IDs")
    assert duplicate.get("alwaysOutputData") is True
    validate = next(node for node in workflow["nodes"] if node["name"] == "Validate JSON")
    assert "$input.all()" in validate["parameters"]["jsCode"]
    assert validate["parameters"]["mode"] == "runOnceForAllItems"
    aggregate = next(node for node in workflow["nodes"] if node["name"] == "Aggregate Categories")
    assert "$('Validate JSON').all()" in aggregate["parameters"]["jsCode"]
    send = next(node for node in workflow["nodes"] if node["name"] == "Send Gmail Report")
    assert send["parameters"]["emailType"] == "html"


def test_subscription_and_storage_reports_are_single_html_emails():
    import json

    subscriptions = json.loads((ROOT / "workflows" / "gmail_subscription_intelligence.json").read_text(encoding="utf-8"))
    storage = json.loads((ROOT / "workflows" / "gmail_storage_intelligence.json").read_text(encoding="utf-8"))
    sub_send = next(node for node in subscriptions["nodes"] if node["name"] == "Send subscription report")
    store_send = next(node for node in storage["nodes"] if node["name"] == "Send storage report")
    assert sub_send["parameters"]["emailType"] == "html"
    assert store_send["parameters"]["emailType"] == "html"
    assert subscriptions["connections"]["Build subscription report"]["main"][0][0]["node"] == "Send subscription report"
    assert storage["connections"]["Build storage report"]["main"][0][0]["node"] == "Send storage report"
    extract = next(node for node in storage["nodes"] if node["name"] == "Extract size metadata")
    assert "m.From" in extract["parameters"]["jsCode"]
    assert "m.Subject" in extract["parameters"]["jsCode"]
    fetch = next(node for node in subscriptions["nodes"] if node["name"] == "Fetch recent mail metadata")
    assert fetch["parameters"]["limit"] == 200
    assert fetch["parameters"]["filters"]["q"] == "newer_than:90d -in:sent -from:me -in:spam -in:trash -in:drafts"
    stats = next(node for node in subscriptions["nodes"] if node["name"] == "Build sender statistics")
    assert "REPORT_RECIPIENT_EMAIL" in stats["parameters"]["jsCode"]
    assert "-from:me" in fetch["parameters"]["filters"]["q"]
    sub_report = next(node for node in subscriptions["nodes"] if node["name"] == "Build subscription report")
    store_report = next(node for node in storage["nodes"] if node["name"] == "Build storage report")
    assert "Open sender mail" in sub_report["parameters"]["jsCode"]
    assert "Open in Gmail" in store_report["parameters"]["jsCode"]
    assert "#all/" in store_report["parameters"]["jsCode"]
