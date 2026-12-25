# Architecture

## Diagram

```mermaid
flowchart TD
    scheduler[Cloud Scheduler] -->|OIDC POST /run| controller[Cloud Run Controller]
    watchdog[Hourly watchdog] -->|OIDC POST /watchdog| controller
    controller -->|activationPolicy ALWAYS/NEVER| sql[(Private Cloud SQL PostgreSQL)]
    controller -->|authenticated webhook| n8n[Cloud Run n8n]
    n8n -->|Gmail API| gmail[Gmail]
    n8n -->|/v1/ai/*| controller
    controller --> openai[OpenAI API]
    controller --> gemini[Gemini API]
    n8n --> sql
    controller --> gcs[GCS lock and state]
    secrets[Secret Manager] --> n8n
    secrets --> controller
```

## Runtime sequence

1. Cloud Scheduler invokes the controller with an OIDC token.
2. The controller acquires a GCS execution lock. Cloud SQL may be stopped, so the lock cannot live only in PostgreSQL.
3. The controller starts Cloud SQL with `activationPolicy=ALWAYS` and waits until the instance is `RUNNABLE`.
4. The controller verifies PostgreSQL connectivity and applies the `gmail_intel` schema if needed.
5. The controller waits for n8n `/health`. n8n cannot start while Cloud SQL is stopped.
6. The controller triggers the matching n8n webhook and polls `gmail_intel.execution_history`.
7. Cleanup always attempts to stop Cloud SQL with `activationPolicy=NEVER` and then releases the lock.
8. The hourly watchdog stops Cloud SQL if it exceeds `MAX_DB_RUNTIME_SECONDS` and no execution is active.

## Why these choices

### Private Cloud SQL without a Serverless VPC Access connector

Cloud SQL has no public IPv4 address. Cloud Run uses Direct VPC egress into a dedicated subnet. Private services access provides the Cloud SQL private IP. This avoids an always-on VPC connector, which would dominate the cost target.

### Durable execution on scale-to-zero Cloud Run

n8n webhooks respond immediately. The controller keeps its own Cloud Run request open and polls PostgreSQL for completion. n8n uses CPU always allocated (`cpu_idle = false`) so workflow work can continue after the webhook response. Cloud Run request timeout is 3600 seconds. Cloud Scheduler only needs to start the controller; its 30-minute limit is not used as the workflow timeout.

### AI provider abstraction

n8n workflows never call OpenAI or Gemini directly. They call the controller gateway. Changing `AI_PROVIDER` switches backends without editing workflow JSON. Missing credentials fail closed; the gateway does not silently switch providers.

### Persistence

n8n uses PostgreSQL, not SQLite. The n8n encryption key is generated once and stored in Secret Manager. Cloud Run local disk is treated as ephemeral.

## Startup latency

Cloud SQL start commonly takes several minutes. n8n cold start adds more time because the database must already be accepting connections. Schedule jobs with that delay in mind. The controller timeout defaults allow up to 10 minutes for SQL readiness and 45 minutes for workflow completion.

## Trade-offs

- Stopping Cloud SQL removes compute charges. Storage, backups, and residual IP charges continue.
- `db-f1-micro` is the cost default and can be tight for n8n. Use `db-g1-small` if you see memory pressure.
- n8n administration is protected by the n8n owner login. Cloud Run itself is reachable so the UI and webhooks work.
- The controller is also reachable so n8n can call the AI gateway. `/run` and `/watchdog` still require Scheduler OIDC. AI routes require the webhook secret.
