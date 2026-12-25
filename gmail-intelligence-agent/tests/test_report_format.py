from ai.report_format import render_report_html


def test_report_html_includes_stats_and_escaped_message_details():
    html = render_report_html(
        {
            "overall_statistics": {
                "total_unread": 1,
                "important_messages": 0,
                "work_emails": 0,
                "financial_emails": 0,
                "promotional_emails": 1,
                "emails_requiring_action": 0,
            },
            "important_emails": [],
            "work_summary": {"count": 0, "highlights": ""},
            "financial_summary": {"count": 0, "highlights": ""},
            "personal_summary": {"count": 0, "highlights": ""},
            "cleanup_recommendations": {
                "unsubscribe_candidates": 1,
                "notes": "Review promotional senders.",
            },
            "report_markdown": "# Gmail Intelligence Report\n\n## Summary\nPromotional mail only.",
        },
        {
            "classifications": [
                {
                    "message_id": "abc123",
                    "sender": "Deals <deals@example.com>",
                    "subject": "Sale <script>alert(1)</script>",
                    "category": "Promotions",
                    "summary": "Flash sale this weekend.",
                }
            ]
        },
    )
    assert "<h1" in html
    assert "Total unread reviewed" in html
    assert "Sale &lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "https://mail.google.com/mail/u/0/#all/abc123" in html
    assert "Open in Gmail" in html
    assert "Review promotional senders." in html
    assert "# Gmail Intelligence Report" not in html
    assert "Promotional mail only." in html


def test_report_html_uses_gmail_from_subject_and_strips_invisible_padding():
    html = render_report_html(
        {"overall_statistics": {"total_unread": 1}, "report_markdown": "One promotional message."},
        {
            "classifications": [
                {
                    "id": "1a2a6dad48ec5dc3",
                    "From": "Strandbags <news@email.strandbags.com.au>",
                    "Subject": "Up to 50% off* handbags and travel in the Big Sale.",
                    "snippet": "Shop your favourite brands: Nere, Antler \u034f \u034f \u200c extra",
                    "labels": [{"id": "CATEGORY_PROMOTIONS", "name": "CATEGORY_PROMOTIONS"}],
                }
            ]
        },
    )
    assert "Strandbags &lt;news@email.strandbags.com.au&gt;" in html
    assert "Up to 50% off* handbags and travel in the Big Sale." in html
    assert "Unknown sender" not in html
    assert "(no subject)" not in html
    assert "\u034f" not in html
    assert "Shop your favourite brands: Nere, Antler extra" in html
    assert "Promotions" in html
    assert "Unclassified" not in html
