# Cost estimation

These figures are planning estimates for `us-central1`, not quotes. Recheck current GCP pricing before deploy. AI usage is extra.

## Assumptions

- Personal mailbox, one concurrent execution
- Cloud Run n8n: 1 vCPU, 2 GiB recommended, min instances 0
- Cloud SQL: `db-f1-micro`, 10 GB HDD, zonal
- Jobs: intelligence 3x/day, subscriptions daily, storage weekly, watchdog hourly
- Average Cloud SQL runtime: about 20–40 minutes per job after startup
- Direct VPC egress, no Serverless VPC Access connector
- Secret Manager and Scheduler stay inside free or near-free tiers at this volume

## Comparison

| Option | Compute | Storage / backup | Networking | Monthly GCP ballpark |
| --- | --- | --- | --- | --- |
| A. Cloud SQL always on | `db-f1-micro` 24/7 | 10 GB + backups | Private IP | About $10–$15 for SQL alone, plus Cloud Run |
| B. Cloud SQL on-demand start/stop | SQL runs only during jobs | 10 GB + backups continue while stopped | Direct VPC, no connector | Target $10–$15 total GCP if runtime stays low |
| C. Compute Engine + Docker Compose | e2-micro or e2-small always on | Persistent disk | Public VM or IAP | Often similar or higher once disk, IP, and ops time are included |

## Line items for option B

| Item | Notes |
| --- | --- |
| Cloud SQL compute | Billed only while `RUNNABLE`. Startup time is billed. |
| Cloud SQL storage | Charged while the instance exists, including stopped periods. |
| Cloud SQL backups | Automated backups continue while stopped. |
| Cloud Run n8n | Request/CPU time during jobs. CPU always allocated while the instance is warm. |
| Cloud Run controller | One long request per job, plus AI gateway calls. |
| Cloud Scheduler | Four jobs; typically within free tier at this volume. |
| Secret Manager | A handful of secrets and accesses. |
| Cloud Storage | Lock/state objects and short backup retention. |
| Artifact Registry | Small image storage. |
| AI APIs | Usage-based. Usually larger than idle GCP cost if many unread messages are classified. |

## Why the $10–$15 target is not guaranteed

- Cloud SQL startup and n8n processing time vary with unread volume.
- `db-f1-micro` may need to be replaced with `db-g1-small`.
- Leaving Cloud SQL running after a failed job increases cost; the watchdog exists to limit that.
- n8n memory is set to 2 GiB by default because 1 GiB is often too small.
- Cross-region traffic, log volume, and backup retention can add cost.

## Safer configuration

If n8n or PostgreSQL shows memory or connection pressure, set `cloud_sql_tier = "db-g1-small"` and keep on-demand start/stop. That is more reliable and more expensive than the micro tier.
