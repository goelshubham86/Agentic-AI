-- Application metadata for Gmail intelligence.
-- n8n continues to use the public schema. This schema is isolated.

CREATE SCHEMA IF NOT EXISTS gmail_intel;

SET search_path TO gmail_intel, public;

CREATE TABLE IF NOT EXISTS processed_emails (
    message_id          TEXT PRIMARY KEY,
    thread_id           TEXT,
    sender              TEXT,
    sender_domain       TEXT,
    subject             TEXT,
    received_at         TIMESTAMPTZ,
    gmail_labels        TEXT[],
    size_estimate       INTEGER,
    has_attachments     BOOLEAN DEFAULT FALSE,
    list_unsubscribe    TEXT,
    snippet             TEXT,
    processing_status   TEXT NOT NULL DEFAULT 'pending',
    first_seen_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_processed_at   TIMESTAMPTZ,
    execution_id        TEXT
);

CREATE INDEX IF NOT EXISTS idx_processed_emails_status
    ON processed_emails (processing_status);
CREATE INDEX IF NOT EXISTS idx_processed_emails_received
    ON processed_emails (received_at);
CREATE INDEX IF NOT EXISTS idx_processed_emails_sender
    ON processed_emails (sender);

CREATE TABLE IF NOT EXISTS classification_results (
    id                  BIGSERIAL PRIMARY KEY,
    message_id          TEXT NOT NULL REFERENCES processed_emails (message_id) ON DELETE CASCADE,
    category            TEXT NOT NULL,
    priority            TEXT NOT NULL,
    importance_score    INTEGER NOT NULL CHECK (importance_score BETWEEN 1 AND 10),
    summary             TEXT NOT NULL,
    requires_action     BOOLEAN NOT NULL DEFAULT FALSE,
    action_deadline     DATE,
    recommended_action  TEXT,
    unsubscribe_candidate BOOLEAN NOT NULL DEFAULT FALSE,
    confidence          NUMERIC(4, 3) NOT NULL CHECK (confidence >= 0 AND confidence <= 1),
    ai_provider         TEXT NOT NULL,
    ai_model            TEXT NOT NULL,
    raw_response        JSONB,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (message_id)
);

CREATE INDEX IF NOT EXISTS idx_classification_category
    ON classification_results (category);
CREATE INDEX IF NOT EXISTS idx_classification_action
    ON classification_results (requires_action);

CREATE TABLE IF NOT EXISTS sender_statistics (
    sender                  TEXT PRIMARY KEY,
    sender_domain           TEXT,
    emails_last_30_days     INTEGER NOT NULL DEFAULT 0,
    emails_last_60_days     INTEGER NOT NULL DEFAULT 0,
    emails_last_90_days     INTEGER NOT NULL DEFAULT 0,
    last_seen_at            TIMESTAMPTZ,
    dominant_category       TEXT,
    promotional_ratio       NUMERIC(4, 3),
    has_list_unsubscribe    BOOLEAN DEFAULT FALSE,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS subscription_recommendations (
    id                      BIGSERIAL PRIMARY KEY,
    sender                  TEXT NOT NULL,
    emails_last_30_days     INTEGER NOT NULL,
    emails_last_90_days     INTEGER NOT NULL,
    category                TEXT NOT NULL,
    recommendation          TEXT NOT NULL,
    reason                  TEXT NOT NULL,
    confidence              NUMERIC(4, 3) NOT NULL,
    approval_required       BOOLEAN NOT NULL DEFAULT TRUE,
    list_unsubscribe        TEXT,
    status                  TEXT NOT NULL DEFAULT 'recommended',
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (sender, created_at)
);

CREATE INDEX IF NOT EXISTS idx_subscription_status
    ON subscription_recommendations (status);

CREATE TABLE IF NOT EXISTS storage_recommendations (
    id                          BIGSERIAL PRIMARY KEY,
    message_id                  TEXT NOT NULL,
    sender                      TEXT,
    subject                     TEXT,
    received_at                 TIMESTAMPTZ,
    message_size_bytes          BIGINT,
    attachment_filenames        TEXT[],
    attachment_sizes_bytes      BIGINT[],
    total_attachment_bytes      BIGINT,
    importance                  TEXT,
    recommended_action          TEXT NOT NULL,
    reason                      TEXT,
    protected_category          BOOLEAN NOT NULL DEFAULT FALSE,
    estimated_recovery_bytes    BIGINT,
    status                      TEXT NOT NULL DEFAULT 'recommended',
    created_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (message_id, created_at)
);

CREATE INDEX IF NOT EXISTS idx_storage_status
    ON storage_recommendations (status);

CREATE TABLE IF NOT EXISTS user_approvals (
    id                      BIGSERIAL PRIMARY KEY,
    target_type             TEXT NOT NULL CHECK (target_type IN ('message', 'sender')),
    target_id               TEXT NOT NULL,
    recommended_action      TEXT NOT NULL CHECK (recommended_action IN ('unsubscribe', 'archive', 'trash')),
    decision                TEXT NOT NULL CHECK (decision IN ('approve', 'reject')),
    reason                  TEXT,
    approval_source         TEXT NOT NULL,
    approved_at             TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    execution_status        TEXT NOT NULL DEFAULT 'pending',
    executed_at             TIMESTAMPTZ,
    dry_run                 BOOLEAN NOT NULL DEFAULT TRUE,
    UNIQUE (target_type, target_id, recommended_action, decision)
);

CREATE INDEX IF NOT EXISTS idx_approvals_status
    ON user_approvals (execution_status);

CREATE TABLE IF NOT EXISTS execution_history (
    execution_id            TEXT PRIMARY KEY,
    job_name                TEXT NOT NULL,
    trigger_source          TEXT NOT NULL,
    status                  TEXT NOT NULL,
    started_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at             TIMESTAMPTZ,
    emails_processed        INTEGER DEFAULT 0,
    ai_provider             TEXT,
    ai_model                TEXT,
    estimated_ai_cost_usd   NUMERIC(10, 4),
    db_started_at           TIMESTAMPTZ,
    db_stopped_at           TIMESTAMPTZ,
    error_message           TEXT,
    details                 JSONB
);

CREATE INDEX IF NOT EXISTS idx_execution_job_started
    ON execution_history (job_name, started_at DESC);

CREATE TABLE IF NOT EXISTS audit_logs (
    id                      BIGSERIAL PRIMARY KEY,
    event_type              TEXT NOT NULL,
    actor                   TEXT NOT NULL,
    target_type             TEXT,
    target_id               TEXT,
    action                  TEXT,
    outcome                 TEXT NOT NULL,
    dry_run                 BOOLEAN NOT NULL DEFAULT TRUE,
    details                 JSONB,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_audit_created
    ON audit_logs (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_audit_event
    ON audit_logs (event_type);

CREATE TABLE IF NOT EXISTS lifecycle_locks (
    lock_name               TEXT PRIMARY KEY,
    holder_id               TEXT NOT NULL,
    acquired_at             TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at              TIMESTAMPTZ NOT NULL,
    metadata                JSONB
);

CREATE TABLE IF NOT EXISTS retention_settings (
    setting_key             TEXT PRIMARY KEY,
    setting_value           TEXT NOT NULL,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

INSERT INTO retention_settings (setting_key, setting_value)
VALUES
    ('email_metadata_days', '90'),
    ('execution_history_days', '30'),
    ('audit_log_days', '365'),
    ('store_full_bodies', 'false')
ON CONFLICT (setting_key) DO NOTHING;
