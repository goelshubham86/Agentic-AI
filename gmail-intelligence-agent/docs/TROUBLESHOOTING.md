# Troubleshooting

## n8n will not start

Cloud SQL is probably stopped. n8n requires PostgreSQL at boot. Start the instance or invoke the controller, then retry `/health`.

## Controller returns 409

Another execution holds the GCS lock. Wait for it to finish or inspect `controller-state` objects. Do not start a second lifecycle operation.

## Controller returns 401

Scheduler OIDC audience must match the controller URL. Confirm the Scheduler job uses the controller service account and the Cloud Run URL as audience.

## Gmail `invalid_grant`

The refresh token expired or was revoked. Testing-mode external apps expire tokens after 7 days. Reconnect the n8n Gmail credential.

## AI gateway 500 about missing credentials

The selected provider key is empty or still `REPLACE_ME`. Upload the key and confirm `AI_PROVIDER` matches the key you populated. The system will not fall back to the other provider.

## Cloud SQL left running

Check controller logs for `cloud_sql_left_running`. The watchdog should stop an idle instance after `MAX_DB_RUNTIME_SECONDS`. You can also set activation policy to `NEVER` manually.

## Workflow imported but does nothing

Map Gmail and Postgres credentials, set `CONTROLLER_BASE_URL` and `REPORT_RECIPIENT_EMAIL`, and confirm the webhook secret matches Secret Manager.

## High cost

Confirm Cloud SQL is stopping after jobs. Check n8n instance hours, SQL storage, and AI token usage. Unread backlog is the usual AI cost driver.

## Cloud SQL rejects `db-f1-micro`

Shared-core tiers require Cloud SQL Enterprise edition. If the project defaults to Enterprise Plus, set `edition = "ENTERPRISE"` on the instance.

## Private connectivity failures

Confirm Direct VPC egress, the Cloud SQL private IP, and the firewall rule that allows TCP 5432 from the Cloud Run subnet.
