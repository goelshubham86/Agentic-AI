# Operations

## Schedules

Timezone: `America/Chicago`

| Job | Default cron | Purpose |
| --- | --- | --- |
| Intelligence | `0 */8 * * *` | Unread mail classification and report |
| Subscriptions | `0 7 * * *` | Recurring sender analysis |
| Storage | `0 8 * * 0` | Large/old attachment analysis |
| Watchdog | `15 * * * *` | Stop Cloud SQL if runtime exceeds the safeguard |
| Approvals | paused | Process recorded approvals after enablement |

## Daily checks

- Latest controller execution status
- Cloud SQL is stopped between jobs
- n8n owner login still works after SQL start
- Gmail credential has not expired
- Report arrived at the configured address

## Manual run

Start Cloud SQL first if you need the n8n UI:

```bash
gcloud sql instances patch INSTANCE_NAME --activation-policy=always
```

Stop it when finished:

```bash
gcloud sql instances patch INSTANCE_NAME --activation-policy=never
```

Prefer the controller for scheduled work so locking and cleanup stay consistent.

## Changing AI providers

See [AI_PROVIDER_CONFIGURATION.md](AI_PROVIDER_CONFIGURATION.md).

## Enabling cleanup later

1. Keep a backup of recommendations and approvals.
2. Add `gmail.modify` only when you are ready.
3. Set `DRY_RUN=false` and `OPERATING_MODE=approval_enabled`.
4. Unpause the approvals Scheduler job.
5. Replace the approval workflow placeholder with native Gmail archive/trash nodes.
6. Never enable permanent deletion.
