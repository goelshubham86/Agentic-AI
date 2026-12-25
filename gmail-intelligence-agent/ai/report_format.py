"""Render a Gmail-safe HTML intelligence report from structured summary data."""

from __future__ import annotations

import html
import re
from typing import Any

_INVISIBLE = re.compile(r"[\u00ad\u034f\u200b-\u200f\u2028\u2029\u202a-\u202e\u2060-\u206f\ufeff]")


def render_report_html(summary: dict[str, Any], payload: dict[str, Any] | None = None) -> str:
    payload = payload or {}
    stats = summary.get("overall_statistics") or payload.get("overall_statistics") or {}
    classifications = payload.get("classifications") or []
    important = summary.get("important_emails") or []

    sections = [
        "<div style=\"font-family:Arial,Helvetica,sans-serif;color:#202124;line-height:1.5;max-width:760px\">",
        "<h1 style=\"font-size:22px;margin:0 0 12px\">Gmail Intelligence Report</h1>",
        "<p style=\"margin:0 0 16px;color:#5f6368\">Recommendation-only dry run. No mailbox changes were made.</p>",
        _stats_table(stats),
        _summary_section(summary),
        _email_table("Messages reviewed", classifications),
        _email_table("Important messages", important),
        _category_section("Work", summary.get("work_summary")),
        _category_section("Financial", summary.get("financial_summary")),
        _category_section("Personal", summary.get("personal_summary")),
        _cleanup_section(summary.get("cleanup_recommendations")),
        "</div>",
    ]
    return "".join(part for part in sections if part)


def _stats_table(stats: dict[str, Any]) -> str:
    rows = [
        ("Total unread reviewed", stats.get("total_unread", 0)),
        ("Important messages", stats.get("important_messages", 0)),
        ("Work emails", stats.get("work_emails", 0)),
        ("Financial emails", stats.get("financial_emails", 0)),
        ("Promotional emails", stats.get("promotional_emails", 0)),
        ("Requiring action", stats.get("emails_requiring_action", 0)),
    ]
    body = "".join(
        "<tr>"
        f"<td style=\"padding:8px 12px;border-bottom:1px solid #e8eaed\">{html.escape(label)}</td>"
        f"<td style=\"padding:8px 12px;border-bottom:1px solid #e8eaed;text-align:right\"><strong>{html.escape(str(value))}</strong></td>"
        "</tr>"
        for label, value in rows
    )
    return (
        "<h2 style=\"font-size:16px;margin:20px 0 8px\">Overview</h2>"
        "<table style=\"border-collapse:collapse;width:100%;background:#f8f9fa\">"
        f"{body}</table>"
    )


def _summary_paragraphs(summary: dict[str, Any]) -> list[str]:
    markdown = str(summary.get("report_markdown") or "").strip()
    if not markdown:
        return ["No summary was generated."]
    paragraphs: list[str] = []
    current: list[str] = []
    for raw in markdown.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            if current:
                paragraphs.append(" ".join(current))
                current = []
            continue
        if line.startswith(("- ", "* ")):
            line = line[2:]
        current.append(line.replace("**", ""))
    if current:
        paragraphs.append(" ".join(current))
    return paragraphs or [markdown.replace("**", "")]


def _summary_section(summary: dict[str, Any]) -> str:
    paragraphs = "".join(
        f"<p style=\"margin:0 0 8px\">{html.escape(_clean(paragraph))}</p>"
        for paragraph in _summary_paragraphs(summary)
    )
    return (
        "<h2 style=\"font-size:16px;margin:20px 0 8px\">Summary</h2>"
        f"{paragraphs}"
    )


def _text_section(title: str, text: str) -> str:
    return (
        f"<h2 style=\"font-size:16px;margin:20px 0 8px\">{html.escape(title)}</h2>"
        f"<p style=\"margin:0\">{html.escape(text)}</p>"
    )


def _clean(value: Any) -> str:
    text = _INVISIBLE.sub("", str(value or ""))
    return re.sub(r"\s+", " ", text).strip()


def _category(row: dict[str, Any]) -> str:
    if row.get("category"):
        return str(row["category"])
    labels = row.get("labels") or row.get("labelIds") or []
    names = []
    for label in labels:
        if isinstance(label, str):
            names.append(label)
        elif isinstance(label, dict):
            names.append(str(label.get("name") or label.get("id") or ""))
    if "CATEGORY_PROMOTIONS" in names:
        return "Promotions"
    if "CATEGORY_SOCIAL" in names:
        return "Social Notifications"
    if "CATEGORY_UPDATES" in names:
        return "Newsletters"
    if "CATEGORY_PERSONAL" in names:
        return "Personal"
    return "Unclassified"


def _email_table(title: str, rows: list[Any]) -> str:
    items = [row for row in rows if isinstance(row, dict)]
    if not items:
        return ""
    body = []
    for row in items:
        sender = html.escape(_clean(row.get("sender") or row.get("From") or row.get("from") or "Unknown sender"))
        subject = html.escape(_clean(row.get("subject") or row.get("Subject") or "(no subject)"))
        category = html.escape(_clean(_category(row)))
        summary = html.escape(_clean(row.get("summary") or row.get("snippet") or ""))
        message_id = str(row.get("message_id") or row.get("id") or "")
        link = ""
        if message_id:
            href = html.escape(f"https://mail.google.com/mail/u/0/#all/{message_id}", quote=True)
            link = f"<div><a href=\"{href}\">Open in Gmail</a></div>"
        body.append(
            "<tr>"
            f"<td style=\"padding:10px 12px;border-bottom:1px solid #e8eaed;vertical-align:top\"><strong>{subject}</strong>"
            f"<div style=\"color:#5f6368\">{sender}</div>{link}</td>"
            f"<td style=\"padding:10px 12px;border-bottom:1px solid #e8eaed;vertical-align:top\">{category}</td>"
            f"<td style=\"padding:10px 12px;border-bottom:1px solid #e8eaed;vertical-align:top\">{summary}</td>"
            "</tr>"
        )
    return (
        f"<h2 style=\"font-size:16px;margin:20px 0 8px\">{html.escape(title)}</h2>"
        "<table style=\"border-collapse:collapse;width:100%\">"
        "<tr>"
        "<th align=\"left\" style=\"padding:8px 12px;border-bottom:2px solid #dadce0\">Message</th>"
        "<th align=\"left\" style=\"padding:8px 12px;border-bottom:2px solid #dadce0\">Category</th>"
        "<th align=\"left\" style=\"padding:8px 12px;border-bottom:2px solid #dadce0\">Notes</th>"
        "</tr>"
        f"{''.join(body)}</table>"
    )


def _category_section(title: str, value: Any) -> str:
    if not isinstance(value, dict):
        return ""
    highlights = str(value.get("highlights") or "").strip()
    count = value.get("count")
    if not highlights and count in (None, 0, "0"):
        return ""
    count_text = f"{count} messages. " if count not in (None, "") else ""
    return _text_section(title, f"{count_text}{highlights}".strip())


def _cleanup_section(value: Any) -> str:
    if not isinstance(value, dict):
        return ""
    notes = str(value.get("notes") or "").strip()
    candidates = value.get("unsubscribe_candidates")
    parts = []
    if candidates not in (None, ""):
        parts.append(f"{candidates} unsubscribe candidate(s).")
    if notes:
        parts.append(notes)
    if not parts:
        return ""
    return _text_section("Cleanup recommendations", " ".join(parts))
