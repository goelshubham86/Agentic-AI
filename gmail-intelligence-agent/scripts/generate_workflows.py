#!/usr/bin/env python3
"""Generate importable n8n workflow JSON files."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "workflows"


def node(
    node_id: str,
    name: str,
    ntype: str,
    x: int,
    y: int,
    parameters: dict,
    type_version: float = 1,
    credentials: dict | None = None,
    always_output_data: bool = False,
) -> dict:
    item = {
        "id": node_id,
        "name": name,
        "type": ntype,
        "typeVersion": type_version,
        "position": [x, y],
        "parameters": parameters,
    }
    if credentials:
        item["credentials"] = credentials
    if always_output_data:
        item["alwaysOutputData"] = True
    return item


def connect(connections: dict, src: str, dst: str, src_index: int = 0) -> None:
    connections.setdefault(src, {}).setdefault("main", [])
    while len(connections[src]["main"]) <= src_index:
        connections[src]["main"].append([])
    connections[src]["main"][src_index].append({"node": dst, "type": "main", "index": 0})


def workflow(name: str, nodes: list[dict], connections: dict) -> dict:
    return {
        "name": name,
        "nodes": nodes,
        "connections": connections,
        "active": False,
        "settings": {
            "executionOrder": "v1",
            "timezone": "America/Chicago",
            "saveManualExecutions": True,
            "callerPolicy": "workflowsFromSameOwner",
        },
        "pinData": {},
        "meta": {"templateCredsSetupCompleted": False},
        "tags": [{"name": "gmail-intelligence"}],
    }


AUTH_CODE = """
const expected = $env.WEBHOOK_AUTH_SECRET;
const headers = $json.headers || {};
const provided = headers['x-webhook-secret'] || headers['X-Webhook-Secret'] || '';
if (!expected || provided !== expected) {
  throw new Error('Unauthorized webhook');
}
const body = $json.body || $json;
return [{ json: { ...body, dry_run: body.dry_run !== false, authenticated: true } }];
"""

COMPLETE_CODE = """
const executionId = $('Validate webhook secret').first().json.execution_id;
return [{
  json: {
    execution_id: executionId,
    status: 'success',
    emails_processed: $json.emails_processed || 0,
    report_markdown: $json.report_markdown || ''
  }
}];
"""


def intelligence() -> dict:
    nodes = [
        node("wh1", "Authenticated Webhook", "n8n-nodes-base.webhook", 0, 300, {
            "httpMethod": "POST",
            "path": "gmail-email-intelligence",
            "responseMode": "onReceived",
            "options": {},
        }, 2),
        node("auth1", "Validate webhook secret", "n8n-nodes-base.code", 220, 300, {"jsCode": AUTH_CODE}, 2),
        node("gmail1", "Gmail - Fetch Unread Messages", "n8n-nodes-base.gmail", 460, 300, {
            "resource": "message",
            "operation": "getAll",
            "returnAll": False,
            "limit": 50,
            "filters": {"q": "is:unread -in:spam -in:trash", "includeSpamTrash": False},
            "options": {"downloadAttachments": False},
        }, 2.1, {"gmailOAuth2": {"id": "gmail", "name": "Gmail account"}}),
        node("meta1", "Extract Metadata", "n8n-nodes-base.code", 700, 300, {"mode": "runOnceForAllItems", "jsCode": """
const items = $input.all();
return items.map(item => {
  const m = item.json;
  const headers = {};
  for (const h of (m.payload?.headers || m.headers || [])) {
    headers[(h.name || '').toLowerCase()] = h.value;
  }
  const sender = m.from || m.From || headers.from || '';
  const subject = m.subject || m.Subject || headers.subject || '';
  const rawLabels = m.labels || m.labelIds || [];
  const labels = rawLabels.map(label => (typeof label === 'string' ? label : (label.name || label.id || ''))).filter(Boolean);
  const snippet = String(m.snippet || '').replace(/[\\u00ad\\u034f\\u200b-\\u200f\\u2028\\u2029\\u202a-\\u202e\\u2060-\\u206f\\ufeff]/g, ' ').replace(/\\s+/g, ' ').trim();
  return { json: {
    message_id: m.id,
    thread_id: m.threadId,
    sender,
    sender_domain: (sender.split('@')[1] || '').replace('>', ''),
    subject,
    received_at: m.internalDate ? new Date(Number(m.internalDate)).toISOString() : null,
    labels,
    size_estimate: m.sizeEstimate || 0,
    snippet,
    list_unsubscribe: headers['list-unsubscribe'] || '',
    body: m.text || snippet || '',
    gmail_link: `https://mail.google.com/mail/u/0/#inbox/${m.id}`
  }};
});
"""}, 2),
        node("body1", "Extract Email Body", "n8n-nodes-base.gmail", 1180, 300, {
            "resource": "message",
            "operation": "get",
            "messageId": "={{ $json.message_id }}",
            "simple": True,
            "options": {"downloadAttachments": False},
        }, 2.1, {"gmailOAuth2": {"id": "gmail", "name": "Gmail account"}}),
        node("san1", "Sanitize HTML", "n8n-nodes-base.code", 1420, 300, {"mode": "runOnceForAllItems", "jsCode": """
const metas = $('Extract Metadata').all().map(item => item.json);
return $input.all().map((item, index) => {
  const incoming = item.json || {};
  const messageId = incoming.id || incoming.messageId || incoming.message_id;
  const meta = metas.find(row => row.message_id === messageId) || metas[index] || {};
  const raw = incoming.text || incoming.snippet || meta.body || '';
  const sanitized = String(raw)
    .replace(/<script[\\s\\S]*?<\\/script>/gi, ' ')
    .replace(/<style[\\s\\S]*?<\\/style>/gi, ' ')
    .replace(/<[^>]+>/g, ' ')
    .replace(/[\\u00ad\\u034f\\u200b-\\u200f\\u2028\\u2029\\u202a-\\u202e\\u2060-\\u206f\\ufeff]/g, ' ')
    .replace(/\\s+/g, ' ')
    .trim()
    .slice(0, 8000);
  return { json: { ...meta, body: sanitized, mark_as_read: false } };
});
"""}, 2),
        node("dup1", "Check Duplicate IDs", "n8n-nodes-base.postgres", 1660, 300, {
            "operation": "executeQuery",
            "query": "SELECT message_id FROM gmail_intel.processed_emails WHERE message_id = $1 AND processing_status = 'completed'",
            "options": {"queryReplacement": "={{ $json.message_id }}"},
        }, 2.5, {"postgres": {"id": "pg", "name": "Gmail Intel Postgres"}}, True),
        node("dupcode1", "Decide duplicate", "n8n-nodes-base.code", 1780, 300, {"mode": "runOnceForAllItems", "jsCode": """
const sanitizedItems = $('Sanitize HTML').all().map(item => item.json);
const lookups = $input.all().map(item => item.json || {});
return sanitizedItems.map((sanitized, index) => ({
  json: { ...sanitized, is_duplicate: Boolean(lookups[index] && lookups[index].message_id) }
}));
"""}, 2),
        node("ai1", "AI Provider Abstraction", "n8n-nodes-base.httpRequest", 2140, 200, {
            "method": "POST",
            "url": "={{ $env.CONTROLLER_BASE_URL }}/v1/ai/classify",
            "sendHeaders": True,
            "headerParameters": {"parameters": [
                {"name": "X-Webhook-Secret", "value": "={{ $env.WEBHOOK_AUTH_SECRET }}"},
                {"name": "Content-Type", "value": "application/json"},
            ]},
            "sendBody": True,
            "specifyBody": "json",
            "jsonBody": "={{ JSON.stringify({ payload: $json }) }}",
            "options": {"timeout": 60000},
        }, 4.2),
        node("val1", "Validate JSON", "n8n-nodes-base.code", 2380, 200, {"mode": "runOnceForAllItems", "jsCode": """
const required = ['message_id','sender','subject','category','priority','importance_score','summary','requires_action','recommended_action','unsubscribe_candidate','confidence'];
const originals = $('Decide duplicate').all().map(item => item.json);
return $input.all().map(item => {
  const result = item.json.result || item.json;
  for (const key of required) {
    if (result[key] === undefined || result[key] === null && key !== 'action_deadline') {
      throw new Error('Invalid classification JSON: missing ' + key);
    }
  }
  const original = originals.find(row => row.message_id === result.message_id) || {};
  return { json: { ...original, classification: result, provider: item.json.provider, model: item.json.model } };
});
"""}, 2),
        node("store1", "Store Results", "n8n-nodes-base.postgres", 2620, 200, {
            "operation": "executeQuery",
            "query": """
INSERT INTO gmail_intel.processed_emails (
  message_id, thread_id, sender, sender_domain, subject, received_at, size_estimate, list_unsubscribe, snippet, processing_status, last_processed_at, execution_id
) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,'completed', NOW(), $10)
ON CONFLICT (message_id) DO UPDATE SET processing_status='completed', last_processed_at=NOW();
INSERT INTO gmail_intel.classification_results (
  message_id, category, priority, importance_score, summary, requires_action, recommended_action, unsubscribe_candidate, confidence, ai_provider, ai_model, raw_response
) VALUES ($1,$11,$12,$13,$14,$15,$16,$17,$18,$19,$20,$21::jsonb)
ON CONFLICT (message_id) DO UPDATE SET category=EXCLUDED.category, summary=EXCLUDED.summary, created_at=NOW();
""",
            "options": {"queryReplacement": "={{ [$json.message_id, $json.thread_id, $json.sender, $json.sender_domain, $json.subject, $json.received_at, $json.size_estimate, $json.list_unsubscribe, $json.snippet, $('Validate webhook secret').first().json.execution_id, $json.classification.category, $json.classification.priority, $json.classification.importance_score, $json.classification.summary, $json.classification.requires_action, $json.classification.recommended_action, $json.classification.unsubscribe_candidate, $json.classification.confidence, $json.provider, $json.model, JSON.stringify($json.classification)] }}"},
        }, 2.5, {"postgres": {"id": "pg", "name": "Gmail Intel Postgres"}}),
        node("agg1", "Aggregate Categories", "n8n-nodes-base.code", 2860, 300, {"mode": "runOnceForAllItems", "jsCode": """
function labelNames(item) {
  const labels = item.labels || item.labelIds || [];
  return labels.map(label => (typeof label === 'string' ? label : (label.name || label.id || ''))).filter(Boolean);
}
function gmailCategory(item) {
  const labels = labelNames(item);
  if (labels.includes('CATEGORY_PROMOTIONS')) return 'Promotions';
  if (labels.includes('CATEGORY_SOCIAL')) return 'Social Notifications';
  if (labels.includes('CATEGORY_UPDATES')) return 'Newsletters';
  if (labels.includes('CATEGORY_PERSONAL')) return 'Personal';
  if (labels.includes('CATEGORY_FORUMS')) return 'Other';
  return 'Other';
}
function clean(value) {
  return String(value || '').replace(/[\\u00ad\\u034f\\u200b-\\u200f\\u2028\\u2029\\u202a-\\u202e\\u2060-\\u206f\\ufeff]/g, ' ').replace(/\\s+/g, ' ').trim();
}
const rows = $('Validate JSON').all().map(i => {
  const item = i.json || {};
  const classification = item.classification || {};
  return {
    message_id: classification.message_id || item.message_id || item.id,
    sender: classification.sender || item.sender || item.From || item.from || '',
    subject: classification.subject || item.subject || item.Subject || '',
    category: classification.category || item.category || gmailCategory(item),
    priority: classification.priority || item.priority || 'Low',
    importance_score: classification.importance_score || item.importance_score || 0,
    summary: clean(classification.summary || item.summary || item.snippet || ''),
    requires_action: Boolean(classification.requires_action ?? item.requires_action),
    recommended_action: classification.recommended_action || item.recommended_action || '',
    unsubscribe_candidate: Boolean(classification.unsubscribe_candidate ?? item.unsubscribe_candidate),
    snippet: clean(item.snippet || ''),
  };
});
const stats = {
  total_unread: rows.length,
  important_messages: rows.filter(r => (r.importance_score || 0) >= 7).length,
  work_emails: rows.filter(r => r.category === 'Work').length,
  financial_emails: rows.filter(r => ['Financial','Banking','Bills and Payments'].includes(r.category)).length,
  promotional_emails: rows.filter(r => ['Promotions','Newsletters'].includes(r.category)).length,
  emails_requiring_action: rows.filter(r => r.requires_action).length,
};
return [{ json: { classifications: rows, overall_statistics: stats, emails_processed: rows.length } }];
"""}, 2),
        node("sum1", "Generate Summary", "n8n-nodes-base.httpRequest", 3100, 300, {
            "method": "POST",
            "url": "={{ $env.CONTROLLER_BASE_URL }}/v1/ai/summarize",
            "sendHeaders": True,
            "headerParameters": {"parameters": [
                {"name": "X-Webhook-Secret", "value": "={{ $env.WEBHOOK_AUTH_SECRET }}"},
                {"name": "Content-Type", "value": "application/json"},
            ]},
            "sendBody": True,
            "specifyBody": "json",
            "jsonBody": "={{ JSON.stringify({ payload: $json }) }}",
            "options": {"timeout": 120000},
        }, 4.2),
        node("mail1", "Send Gmail Report", "n8n-nodes-base.gmail", 3340, 300, {
            "resource": "message",
            "operation": "send",
            "sendTo": "={{ $env.REPORT_RECIPIENT_EMAIL }}",
            "subject": "Gmail intelligence report",
            "emailType": "html",
            "message": "={{ $json.result.report_html || $json.report_html || $json.result.report_markdown || $json.report_markdown || '<p>No unread messages processed.</p>' }}",
            "options": {"appendAttribution": False},
        }, 2.1, {"gmailOAuth2": {"id": "gmail", "name": "Gmail account"}}),
        node("done1", "Record completion", "n8n-nodes-base.postgres", 3580, 300, {
            "operation": "executeQuery",
            "query": "UPDATE gmail_intel.execution_history SET status='success', finished_at=NOW(), emails_processed=$2 WHERE execution_id=$1",
            "options": {"queryReplacement": "={{ [$('Validate webhook secret').first().json.execution_id, $('Aggregate Categories').first().json.emails_processed] }}"},
        }, 2.5, {"postgres": {"id": "pg", "name": "Gmail Intel Postgres"}}),
        node("note1", "Read-only note", "n8n-nodes-base.stickyNote", 460, 80, {
            "content": "Read-only workflow. Never mark messages as read. Never archive, trash, or unsubscribe. AI calls go through the controller so OpenAI/Gemini can be switched without editing this workflow.",
            "height": 180,
            "width": 360,
        }, 1),
    ]
    connections: dict = {}
    connect(connections, "Authenticated Webhook", "Validate webhook secret")
    connect(connections, "Validate webhook secret", "Gmail - Fetch Unread Messages")
    connect(connections, "Gmail - Fetch Unread Messages", "Extract Metadata")
    connect(connections, "Extract Metadata", "Extract Email Body")
    connect(connections, "Extract Email Body", "Sanitize HTML")
    connect(connections, "Sanitize HTML", "Check Duplicate IDs")
    connect(connections, "Check Duplicate IDs", "Decide duplicate")
    connect(connections, "Decide duplicate", "AI Provider Abstraction")
    connect(connections, "AI Provider Abstraction", "Validate JSON")
    connect(connections, "Validate JSON", "Store Results")
    connect(connections, "Store Results", "Aggregate Categories")
    connect(connections, "Aggregate Categories", "Generate Summary")
    connect(connections, "Generate Summary", "Send Gmail Report")
    connect(connections, "Send Gmail Report", "Record completion")
    return workflow("Gmail - AI Email Intelligence", nodes, connections)


def subscriptions() -> dict:
    nodes = [
        node("wh2", "Authenticated Webhook", "n8n-nodes-base.webhook", 0, 300, {
            "httpMethod": "POST", "path": "gmail-subscription-intelligence", "responseMode": "onReceived", "options": {},
        }, 2),
        node("auth2", "Validate webhook secret", "n8n-nodes-base.code", 240, 300, {"jsCode": AUTH_CODE}, 2),
        node("gmail2", "Fetch recent mail metadata", "n8n-nodes-base.gmail", 480, 300, {
            "resource": "message", "operation": "getAll", "returnAll": False, "limit": 200,
            "filters": {"q": "newer_than:90d -in:sent -from:me -in:spam -in:trash -in:drafts"},
            "options": {"downloadAttachments": False},
        }, 2.1, {"gmailOAuth2": {"id": "gmail", "name": "Gmail account"}}),
        node("stats2", "Build sender statistics", "n8n-nodes-base.code", 740, 300, {"mode": "runOnceForAllItems", "jsCode": """
const now = Date.now();
const bySender = {};
const ownEmail = String($env.REPORT_RECIPIENT_EMAIL || '').toLowerCase();
for (const item of $input.all()) {
  const m = item.json;
  const headers = {};
  for (const h of (m.payload?.headers || m.headers || [])) headers[(h.name||'').toLowerCase()] = h.value;
  const sender = (m.from || m.From || headers.from || 'unknown').toLowerCase();
  if (ownEmail && sender.includes(ownEmail)) continue;
  const subject = m.subject || m.Subject || '';
  const ageDays = m.internalDate ? (now - Number(m.internalDate)) / 86400000 : 999;
  bySender[sender] ||= { sender, emails_last_30_days: 0, emails_last_60_days: 0, emails_last_90_days: 0, list_unsubscribe: headers['list-unsubscribe'] || '', subjects: [] };
  if (ageDays <= 90) bySender[sender].emails_last_90_days += 1;
  if (ageDays <= 60) bySender[sender].emails_last_60_days += 1;
  if (ageDays <= 30) bySender[sender].emails_last_30_days += 1;
  if (subject) bySender[sender].subjects.push(subject);
}
return Object.values(bySender)
  .filter(s => s.emails_last_90_days >= 3)
  .map(s => ({ json: s }));
"""}, 2),
        node("ai2", "AI subscription analysis", "n8n-nodes-base.httpRequest", 1000, 300, {
            "method": "POST",
            "url": "={{ $env.CONTROLLER_BASE_URL }}/v1/ai/subscriptions",
            "sendHeaders": True,
            "headerParameters": {"parameters": [
                {"name": "X-Webhook-Secret", "value": "={{ $env.WEBHOOK_AUTH_SECRET }}"},
                {"name": "Content-Type", "value": "application/json"},
            ]},
            "sendBody": True, "specifyBody": "json",
            "jsonBody": "={{ JSON.stringify({ payload: $json }) }}",
        }, 4.2),
        node("guard2", "Protect transactional senders", "n8n-nodes-base.code", 1260, 300, {"mode": "runOnceForAllItems", "jsCode": """
const blocked = ['financial','bank','security','account','invoice','receipt','insurance','government'];
return $input.all().map(item => {
  const result = { ...(item.json.result || item.json) };
  const sender = String(result.sender || '').toLowerCase();
  if (blocked.some(word => sender.includes(word) || String(result.category||'').toLowerCase().includes(word))) {
    result.recommendation = 'Keep';
    result.approval_required = true;
    result.reason = 'Transactional, financial, security, or account-related senders are never unsubscribed automatically.';
  }
  result.approval_required = true;
  return { json: result };
});
"""}, 2),
        node("store2", "Store recommendations", "n8n-nodes-base.postgres", 1520, 300, {
            "operation": "executeQuery",
            "query": """
INSERT INTO gmail_intel.subscription_recommendations (
 sender, emails_last_30_days, emails_last_90_days, category, recommendation, reason, confidence, approval_required, status
) VALUES ($1,$2,$3,$4,$5,$6,$7, TRUE, 'recommended')
""",
            "options": {"queryReplacement": "={{ [$json.sender, $json.emails_last_30_days, $json.emails_last_90_days, $json.category, $json.recommendation, $json.reason, $json.confidence] }}"},
        }, 2.5, {"postgres": {"id": "pg", "name": "Gmail Intel Postgres"}}),
        node("agg2", "Build subscription report", "n8n-nodes-base.code", 1780, 300, {"mode": "runOnceForAllItems", "jsCode": """
const rows = $('Protect transactional senders').all().map(item => item.json || {});
const esc = (value) => String(value || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const senderEmail = (value) => {
  const text = String(value || '');
  const match = text.match(/<([^>]+)>/);
  return (match ? match[1] : text).trim();
};
const body = rows.map(row => {
  const email = senderEmail(row.sender);
  const href = email ? `https://mail.google.com/mail/u/0/#search/${encodeURIComponent('from:' + email)}` : '';
  const link = href ? `<div><a href="${esc(href)}">Open sender mail</a></div>` : '';
  return `<tr>
  <td style="padding:8px 12px;border-bottom:1px solid #e8eaed">${esc(row.sender)}${link}</td>
  <td style="padding:8px 12px;border-bottom:1px solid #e8eaed">${esc(row.emails_last_30_days)}</td>
  <td style="padding:8px 12px;border-bottom:1px solid #e8eaed">${esc(row.emails_last_90_days)}</td>
  <td style="padding:8px 12px;border-bottom:1px solid #e8eaed">${esc(row.recommendation)}</td>
  <td style="padding:8px 12px;border-bottom:1px solid #e8eaed">${esc(row.reason)}</td>
</tr>`;
}).join('');
const html = `<div style="font-family:Arial,Helvetica,sans-serif;color:#202124;line-height:1.5;max-width:760px">
<h1 style="font-size:22px;margin:0 0 12px">Gmail Subscription Recommendations</h1>
<p style="margin:0 0 16px;color:#5f6368">Recommendation-only dry run. No unsubscribe actions were taken.</p>
<p>${rows.length} sender(s) reviewed.</p>
<table style="border-collapse:collapse;width:100%">
<tr>
  <th align="left" style="padding:8px 12px;border-bottom:2px solid #dadce0">Sender</th>
  <th align="left" style="padding:8px 12px;border-bottom:2px solid #dadce0">30 days</th>
  <th align="left" style="padding:8px 12px;border-bottom:2px solid #dadce0">90 days</th>
  <th align="left" style="padding:8px 12px;border-bottom:2px solid #dadce0">Recommendation</th>
  <th align="left" style="padding:8px 12px;border-bottom:2px solid #dadce0">Reason</th>
</tr>
${body || '<tr><td colspan="5" style="padding:8px 12px">No recurring senders met the review threshold.</td></tr>'}
</table>
</div>`;
return [{ json: { report_html: html, emails_processed: rows.length } }];
"""}, 2),
        node("mail2", "Send subscription report", "n8n-nodes-base.gmail", 2020, 300, {
            "resource": "message", "operation": "send",
            "sendTo": "={{ $env.REPORT_RECIPIENT_EMAIL }}",
            "subject": "Gmail subscription recommendations",
            "emailType": "html",
            "message": "={{ $json.report_html }}",
            "options": {"appendAttribution": False},
        }, 2.1, {"gmailOAuth2": {"id": "gmail", "name": "Gmail account"}}),
        node("done2", "Record completion", "n8n-nodes-base.postgres", 2260, 300, {
            "operation": "executeQuery",
            "query": "UPDATE gmail_intel.execution_history SET status='success', finished_at=NOW() WHERE execution_id=$1",
            "options": {"queryReplacement": "={{ [$('Validate webhook secret').first().json.execution_id] }}"},
        }, 2.5, {"postgres": {"id": "pg", "name": "Gmail Intel Postgres"}}),
    ]
    connections: dict = {}
    sequence = [n["name"] for n in nodes]
    for src, dst in zip(sequence, sequence[1:]):
        connect(connections, src, dst)
    return workflow("Gmail - Subscription Intelligence", nodes, connections)


def storage() -> dict:
    nodes = [
        node("wh3", "Authenticated Webhook", "n8n-nodes-base.webhook", 0, 300, {
            "httpMethod": "POST", "path": "gmail-storage-intelligence", "responseMode": "onReceived", "options": {},
        }, 2),
        node("auth3", "Validate webhook secret", "n8n-nodes-base.code", 240, 300, {"jsCode": AUTH_CODE}, 2),
        node("gmail3", "Find large or old attachment mail", "n8n-nodes-base.gmail", 500, 300, {
            "resource": "message", "operation": "getAll", "returnAll": False, "limit": 50,
            "filters": {"q": "larger:10M has:attachment OR older_than:2y has:attachment OR larger:5M older_than:1y OR category:promotions older_than:6m OR has:attachment larger:20M"},
            "options": {"downloadAttachments": False},
        }, 2.1, {"gmailOAuth2": {"id": "gmail", "name": "Gmail account"}}),
        node("meta3", "Extract size metadata", "n8n-nodes-base.code", 780, 300, {"mode": "runOnceForAllItems", "jsCode": """
return $input.all().map(item => {
  const m = item.json;
  const parts = [];
  const walk = (part) => {
    if (!part) return;
    if (part.filename) {
      parts.push({ filename: part.filename, size: part.body?.size || 0 });
    }
    (part.parts || []).forEach(walk);
  };
  walk(m.payload);
  const attachmentBytes = parts.reduce((sum, p) => sum + (p.size || 0), 0);
  return { json: {
    message_id: m.id,
    sender: m.from || m.From || '',
    subject: m.subject || m.Subject || '',
    received_at: m.internalDate ? new Date(Number(m.internalDate)).toISOString() : null,
    message_size_bytes: m.sizeEstimate || 0,
    attachment_filenames: parts.map(p => p.filename),
    attachment_sizes_bytes: parts.map(p => p.size || 0),
    total_attachment_bytes: attachmentBytes,
    estimated_recovery_bytes: attachmentBytes || m.sizeEstimate || 0
  }};
});
"""}, 2),
        node("ai3", "AI storage analysis", "n8n-nodes-base.httpRequest", 1040, 300, {
            "method": "POST",
            "url": "={{ $env.CONTROLLER_BASE_URL }}/v1/ai/storage",
            "sendHeaders": True,
            "headerParameters": {"parameters": [
                {"name": "X-Webhook-Secret", "value": "={{ $env.WEBHOOK_AUTH_SECRET }}"},
                {"name": "Content-Type", "value": "application/json"},
            ]},
            "sendBody": True, "specifyBody": "json",
            "jsonBody": "={{ JSON.stringify({ payload: $json }) }}",
        }, 4.2),
        node("guard3", "Protect sensitive records", "n8n-nodes-base.code", 1300, 300, {"mode": "runOnceForAllItems", "jsCode": """
const sources = $('Extract size metadata').all().map(item => item.json);
return $input.all().map((item, index) => {
const resultJson = item.json.result || item.json;
const src = sources.find(row => row.message_id === resultJson.message_id) || sources[index] || {};
const result = { ...src, ...resultJson };
const text = `${result.subject || ''} ${result.sender || ''}`.toLowerCase();
const protectedWords = ['tax','w-2','1099','irs','statement','bank','insurance','medical','health','legal','uscis','immigration','passport','visa','security'];
if (protectedWords.some(w => text.includes(w))) {
  result.protected_category = true;
  result.recommended_action = 'Keep';
  result.reason = 'Protected financial, legal, medical, government, or security correspondence is never deleted automatically.';
}
return { json: result };
});
"""}, 2),
        node("store3", "Store storage recommendations", "n8n-nodes-base.postgres", 1560, 300, {
            "operation": "executeQuery",
            "query": """
INSERT INTO gmail_intel.storage_recommendations (
 message_id, sender, subject, received_at, message_size_bytes, total_attachment_bytes, importance, recommended_action, reason, protected_category, estimated_recovery_bytes, status
) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,'recommended')
""",
            "options": {"queryReplacement": "={{ [$json.message_id, $json.sender, $json.subject, $json.received_at, $json.message_size_bytes, $json.total_attachment_bytes, $json.importance, $json.recommended_action, $json.reason, $json.protected_category, $json.estimated_recovery_bytes] }}"},
        }, 2.5, {"postgres": {"id": "pg", "name": "Gmail Intel Postgres"}}),
        node("agg3", "Build storage report", "n8n-nodes-base.code", 1820, 300, {"mode": "runOnceForAllItems", "jsCode": """
const rows = $('Protect sensitive records').all().map(item => item.json || {});
const esc = (value) => String(value || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const body = rows.map(row => {
  const href = row.message_id ? `https://mail.google.com/mail/u/0/#all/${row.message_id}` : '';
  const link = href ? `<div><a href="${esc(href)}">Open in Gmail</a></div>` : '';
  return `<tr>
  <td style="padding:8px 12px;border-bottom:1px solid #e8eaed"><strong>${esc(row.subject || '(no subject)')}</strong><div style="color:#5f6368">${esc(row.sender)}</div>${link}</td>
  <td style="padding:8px 12px;border-bottom:1px solid #e8eaed">${esc(row.recommended_action)}</td>
  <td style="padding:8px 12px;border-bottom:1px solid #e8eaed">${esc(row.reason)}</td>
</tr>`;
}).join('');
const html = `<div style="font-family:Arial,Helvetica,sans-serif;color:#202124;line-height:1.5;max-width:760px">
<h1 style="font-size:22px;margin:0 0 12px">Gmail Storage Recommendations</h1>
<p style="margin:0 0 16px;color:#5f6368">Recommendation-only dry run. No messages were deleted. Gmail storage is shared with Google Drive and Google Photos.</p>
<p>${rows.length} message(s) reviewed.</p>
<table style="border-collapse:collapse;width:100%">
<tr>
  <th align="left" style="padding:8px 12px;border-bottom:2px solid #dadce0">Message</th>
  <th align="left" style="padding:8px 12px;border-bottom:2px solid #dadce0">Recommendation</th>
  <th align="left" style="padding:8px 12px;border-bottom:2px solid #dadce0">Reason</th>
</tr>
${body || '<tr><td colspan="3" style="padding:8px 12px">No large or old messages matched the storage search.</td></tr>'}
</table>
</div>`;
return [{ json: { report_html: html, emails_processed: rows.length } }];
"""}, 2),
        node("mail3", "Send storage report", "n8n-nodes-base.gmail", 2060, 300, {
            "resource": "message", "operation": "send",
            "sendTo": "={{ $env.REPORT_RECIPIENT_EMAIL }}",
            "subject": "Gmail storage recommendations",
            "emailType": "html",
            "message": "={{ $json.report_html }}",
            "options": {"appendAttribution": False},
        }, 2.1, {"gmailOAuth2": {"id": "gmail", "name": "Gmail account"}}),
        node("done3", "Record completion", "n8n-nodes-base.postgres", 2300, 300, {
            "operation": "executeQuery",
            "query": "UPDATE gmail_intel.execution_history SET status='success', finished_at=NOW() WHERE execution_id=$1",
            "options": {"queryReplacement": "={{ [$('Validate webhook secret').first().json.execution_id] }}"},
        }, 2.5, {"postgres": {"id": "pg", "name": "Gmail Intel Postgres"}}),
    ]
    connections: dict = {}
    sequence = [n["name"] for n in nodes]
    for src, dst in zip(sequence, sequence[1:]):
        connect(connections, src, dst)
    return workflow("Gmail - Storage Intelligence", nodes, connections)


def approvals() -> dict:
    nodes = [
        node("wh4", "Authenticated Webhook", "n8n-nodes-base.webhook", 0, 300, {
            "httpMethod": "POST", "path": "gmail-approval-cleanup", "responseMode": "onReceived", "options": {},
        }, 2),
        node("auth4", "Validate webhook secret", "n8n-nodes-base.code", 240, 300, {"jsCode": AUTH_CODE}, 2),
        node("mode4", "Enforce recommendation-only mode", "n8n-nodes-base.code", 500, 300, {"jsCode": """
const dryRun = $env.DRY_RUN !== 'false';
const mode = $env.OPERATING_MODE || 'recommendation_only';
if (dryRun || mode !== 'approval_enabled') {
  return [{ json: { skipped: true, reason: 'Destructive Gmail actions are disabled. DRY_RUN=true and recommendation_only mode are the defaults.', dry_run: true } }];
}
return [{ json: { skipped: false, dry_run: false } }];
"""}, 2),
        node("if4", "Skip if dry run", "n8n-nodes-base.if", 760, 300, {
            "conditions": {
                "combinator": "and",
                "options": {
                    "caseSensitive": True,
                    "leftValue": "",
                    "typeValidation": "loose",
                    "version": 2,
                },
                "conditions": [
                    {
                        "leftValue": "={{ $json.skipped }}",
                        "rightValue": "",
                        "operator": {"type": "boolean", "operation": "true", "singleValue": True},
                    }
                ],
            },
            "looseTypeValidation": True,
        }, 2.2),
        node("load4", "Load approved actions", "n8n-nodes-base.postgres", 1020, 180, {
            "operation": "executeQuery",
            "query": "SELECT * FROM gmail_intel.user_approvals WHERE decision='approve' AND execution_status='pending'",
        }, 2.5, {"postgres": {"id": "pg", "name": "Gmail Intel Postgres"}}),
        node("exec4", "Execute approved Gmail action", "n8n-nodes-base.code", 1280, 180, {"jsCode": """
// Gmail mutations are intentionally not executed in this node.
// After DRY_RUN is disabled and operating mode is approval_enabled, replace this
// with native Gmail nodes for archive / trash / label, one approved item at a time.
const item = $json;
return [{ json: { ...item, execution_status: 'blocked_until_explicit_enablement', note: 'No Gmail modification performed.' } }];
"""}, 2),
        node("audit4", "Write audit record", "n8n-nodes-base.postgres", 1540, 300, {
            "operation": "executeQuery",
            "query": """
INSERT INTO gmail_intel.audit_logs (event_type, actor, target_type, target_id, action, outcome, dry_run, details)
VALUES ('approval_workflow', 'n8n', 'workflow', $1, 'review', 'completed', TRUE, $2::jsonb)
""",
            "options": {"queryReplacement": "={{ [$('Validate webhook secret').first().json.execution_id, JSON.stringify($json)] }}"},
        }, 2.5, {"postgres": {"id": "pg", "name": "Gmail Intel Postgres"}}),
        node("done4", "Record completion", "n8n-nodes-base.postgres", 1800, 300, {
            "operation": "executeQuery",
            "query": "UPDATE gmail_intel.execution_history SET status='success', finished_at=NOW() WHERE execution_id=$1",
            "options": {"queryReplacement": "={{ [$('Validate webhook secret').first().json.execution_id] }}"},
        }, 2.5, {"postgres": {"id": "pg", "name": "Gmail Intel Postgres"}}),
        node("note4", "Approval safety", "n8n-nodes-base.stickyNote", 500, 60, {
            "content": "Approval workflow. Default mode never archives, trashes, or unsubscribes. Permanent deletion is not implemented. Approved trash uses Gmail Trash only after explicit enablement.",
            "height": 160, "width": 380,
        }, 1),
    ]
    connections: dict = {}
    connect(connections, "Authenticated Webhook", "Validate webhook secret")
    connect(connections, "Validate webhook secret", "Enforce recommendation-only mode")
    connect(connections, "Enforce recommendation-only mode", "Skip if dry run")
    connect(connections, "Skip if dry run", "Write audit record", 0)
    connect(connections, "Skip if dry run", "Load approved actions", 1)
    connect(connections, "Load approved actions", "Execute approved Gmail action")
    connect(connections, "Execute approved Gmail action", "Write audit record")
    connect(connections, "Write audit record", "Record completion")
    return workflow("Gmail - Approval and Cleanup", nodes, connections)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    files = {
        "gmail_email_intelligence.json": intelligence(),
        "gmail_subscription_intelligence.json": subscriptions(),
        "gmail_storage_intelligence.json": storage(),
        "gmail_approval_cleanup.json": approvals(),
    }
    for name, payload in files.items():
        path = OUT / name
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
