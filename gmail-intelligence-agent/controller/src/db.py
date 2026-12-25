"""PostgreSQL helpers for application metadata."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import psycopg
from psycopg.rows import dict_row

def _schema_path() -> Path:
    candidates = [
        Path(__file__).resolve().parents[2] / "sql" / "schema.sql",
        Path("/app/sql/schema.sql"),
        Path(__file__).resolve().parents[1] / "sql" / "schema.sql",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return candidates[0]


SCHEMA_PATH = _schema_path()


class Database:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn

    def connect(self) -> psycopg.Connection:
        return psycopg.connect(self.dsn, row_factory=dict_row)

    def ping(self) -> bool:
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1 AS ok")
                row = cur.fetchone()
                return bool(row and row["ok"] == 1)

    def apply_schema(self) -> None:
        sql = SCHEMA_PATH.read_text(encoding="utf-8")
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(sql)
            conn.commit()

    def record_execution(self, record: dict[str, Any]) -> None:
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO gmail_intel.execution_history (
                        execution_id, job_name, trigger_source, status, started_at,
                        finished_at, emails_processed, ai_provider, ai_model,
                        error_message, details
                    ) VALUES (
                        %(execution_id)s, %(job_name)s, %(trigger_source)s, %(status)s,
                        NOW(), %(finished_at)s, %(emails_processed)s, %(ai_provider)s,
                        %(ai_model)s, %(error_message)s, %(details)s
                    )
                    ON CONFLICT (execution_id) DO UPDATE SET
                        status = EXCLUDED.status,
                        finished_at = EXCLUDED.finished_at,
                        emails_processed = EXCLUDED.emails_processed,
                        error_message = EXCLUDED.error_message,
                        details = EXCLUDED.details
                    """,
                    record,
                )
            conn.commit()

    def get_execution(self, execution_id: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT * FROM gmail_intel.execution_history WHERE execution_id = %s",
                    (execution_id,),
                )
                return cur.fetchone()

    def list_intelligence_recommendations(self, limit: int = 200) -> list[dict[str, Any]]:
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT p.message_id, p.sender, p.subject, p.received_at,
                           c.category, c.recommended_action, c.unsubscribe_candidate,
                           c.summary, c.requires_action
                    FROM gmail_intel.classification_results c
                    JOIN gmail_intel.processed_emails p ON p.message_id = c.message_id
                    ORDER BY c.created_at DESC
                    LIMIT %s
                    """,
                    (limit,),
                )
                return list(cur.fetchall())

    def list_subscription_recommendations(self, limit: int = 200) -> list[dict[str, Any]]:
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT DISTINCT ON (sender)
                           sender, emails_last_30_days, emails_last_90_days, category,
                           recommendation, reason, confidence, created_at
                    FROM gmail_intel.subscription_recommendations
                    ORDER BY sender, created_at DESC
                    LIMIT %s
                    """,
                    (limit,),
                )
                return list(cur.fetchall())

    def list_storage_recommendations(self, limit: int = 200) -> list[dict[str, Any]]:
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT DISTINCT ON (message_id)
                           message_id, sender, subject, recommended_action, reason,
                           protected_category, estimated_recovery_bytes, created_at
                    FROM gmail_intel.storage_recommendations
                    ORDER BY message_id, created_at DESC
                    LIMIT %s
                    """,
                    (limit,),
                )
                return list(cur.fetchall())

    def write_audit(self, event: dict[str, Any]) -> None:
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO gmail_intel.audit_logs (
                        event_type, actor, target_type, target_id, action, outcome, dry_run, details
                    ) VALUES (
                        %(event_type)s, %(actor)s, %(target_type)s, %(target_id)s,
                        %(action)s, %(outcome)s, %(dry_run)s, %(details)s
                    )
                    """,
                    event,
                )
            conn.commit()
