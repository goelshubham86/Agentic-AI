# n8n setup

## First launch

1. Open the n8n Cloud Run URL.
2. Create the owner account immediately. Until that account exists, the editor is not protected by n8n login.
3. Confirm `/health` returns success. The health path is `/health` because Cloud Run reserves `/healthz`.

n8n is configured for PostgreSQL, timezone `America/Chicago`, execution pruning, and a Secret Manager encryption key.

## Import workflows

In n8n: Workflows → Import from file.

Import, in any order:

- `workflows/gmail_email_intelligence.json`
- `workflows/gmail_subscription_intelligence.json`
- `workflows/gmail_storage_intelligence.json`
- `workflows/gmail_approval_cleanup.json`

Leave them inactive until credentials are mapped. Cloud Scheduler triggers them through the controller; n8n Schedule Trigger nodes are not required.

## Credentials to create

1. **Gmail account** — Gmail OAuth2
2. **Gmail Intel Postgres** — host = Cloud SQL private IP, database `n8n`, user `n8n`, SSL enabled

Map those credentials onto every Gmail and Postgres node after import.

## Environment variables used by workflows

- `WEBHOOK_AUTH_SECRET`
- `CONTROLLER_BASE_URL`
- `REPORT_RECIPIENT_EMAIL`
- `DRY_RUN`
- `OPERATING_MODE`
- `AI_PROVIDER`

`CONTROLLER_BASE_URL` is written by `scripts/deploy.sh` after the controller URL exists.

## Webhook paths

- `/webhook/gmail-email-intelligence`
- `/webhook/gmail-subscription-intelligence`
- `/webhook/gmail-storage-intelligence`
- `/webhook/gmail-approval-cleanup`

Each webhook expects header `X-Webhook-Secret`.

## Persistence notes

Do not rely on the container filesystem. Workflows, credentials, and execution records live in Cloud SQL. If the encryption key changes, stored credentials cannot be decrypted.
