"""Runtime configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass


def _bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _int(name: str, default: int) -> int:
    raw = os.getenv(name)
    return int(raw) if raw not in (None, "") else default


def _float(name: str, default: float) -> float:
    raw = os.getenv(name)
    return float(raw) if raw not in (None, "") else default


@dataclass(frozen=True)
class Settings:
    project_id: str
    region: str
    cloud_sql_instance: str
    db_host: str
    db_port: int
    db_name: str
    db_user: str
    db_password: str
    app_db_schema: str
    n8n_base_url: str
    webhook_auth_secret: str
    approval_screen_secret: str
    mailbox_id: str
    firestore_database: str
    controller_state_bucket: str
    backup_bucket: str
    ai_provider: str
    ai_model: str
    ai_temperature: float
    ai_max_output_tokens: int
    ai_request_timeout: int
    ai_retry_count: int
    ai_fallback_enabled: bool
    openai_api_key: str
    gemini_api_key: str
    dry_run: bool
    operating_mode: str
    cloud_sql_start_timeout_seconds: int
    cloud_sql_poll_interval_seconds: int
    workflow_timeout_seconds: int
    max_db_runtime_seconds: int
    keep_cloud_sql_running: bool
    timezone: str
    lock_ttl_seconds: int

    @property
    def sqlalchemy_dsn(self) -> str:
        return (
            f"host={self.db_host} port={self.db_port} dbname={self.db_name} "
            f"user={self.db_user} password={self.db_password} "
            f"sslmode={os.getenv('DB_SSLMODE', 'require')}"
        )


def load_settings() -> Settings:
    provider = os.getenv("AI_PROVIDER", "openai").strip().lower()
    if provider not in {"openai", "gemini"}:
        raise ValueError("AI_PROVIDER must be 'openai' or 'gemini'")

    return Settings(
        project_id=os.getenv("GCP_PROJECT_ID", ""),
        region=os.getenv("GCP_REGION", "us-central1"),
        cloud_sql_instance=os.getenv("CLOUD_SQL_INSTANCE", ""),
        db_host=os.getenv("DB_HOST", "127.0.0.1"),
        db_port=_int("DB_PORT", 5432),
        db_name=os.getenv("DB_NAME", "n8n"),
        db_user=os.getenv("DB_USER", "n8n"),
        db_password=os.getenv("DB_PASSWORD", ""),
        app_db_schema=os.getenv("APP_DB_SCHEMA", "gmail_intel"),
        n8n_base_url=os.getenv("N8N_BASE_URL", "http://localhost:5678").rstrip("/"),
        webhook_auth_secret=os.getenv("WEBHOOK_AUTH_SECRET", ""),
        approval_screen_secret=os.getenv("APPROVAL_SCREEN_SECRET", ""),
        mailbox_id=os.getenv("MAILBOX_ID", "default"),
        firestore_database=os.getenv("FIRESTORE_DATABASE", "(default)"),
        controller_state_bucket=os.getenv("CONTROLLER_STATE_BUCKET", ""),
        backup_bucket=os.getenv("BACKUP_BUCKET", ""),
        ai_provider=provider,
        ai_model=os.getenv("AI_MODEL", ""),
        ai_temperature=_float("AI_TEMPERATURE", 0.1),
        ai_max_output_tokens=_int("AI_MAX_OUTPUT_TOKENS", 2048),
        ai_request_timeout=_int("AI_REQUEST_TIMEOUT", 60),
        ai_retry_count=_int("AI_RETRY_COUNT", 3),
        ai_fallback_enabled=_bool("AI_FALLBACK_ENABLED", False),
        openai_api_key=os.getenv("OPENAI_API_KEY", ""),
        gemini_api_key=os.getenv("GEMINI_API_KEY", ""),
        dry_run=_bool("DRY_RUN", True),
        operating_mode=os.getenv("OPERATING_MODE", "recommendation_only"),
        cloud_sql_start_timeout_seconds=_int("CLOUD_SQL_START_TIMEOUT_SECONDS", 600),
        cloud_sql_poll_interval_seconds=_int("CLOUD_SQL_POLL_INTERVAL_SECONDS", 10),
        workflow_timeout_seconds=_int("WORKFLOW_TIMEOUT_SECONDS", 2700),
        max_db_runtime_seconds=_int("MAX_DB_RUNTIME_SECONDS", 3600),
        keep_cloud_sql_running=_bool("KEEP_CLOUD_SQL_RUNNING", False),
        timezone=os.getenv("TIMEZONE", "America/Chicago"),
        lock_ttl_seconds=_int("LOCK_TTL_SECONDS", 3900),
    )


JOB_WEBHOOKS = {
    "intelligence": "/webhook/gmail-email-intelligence",
    "subscriptions": "/webhook/gmail-subscription-intelligence",
    "storage": "/webhook/gmail-storage-intelligence",
    "approvals": "/webhook/gmail-approval-cleanup",
}
