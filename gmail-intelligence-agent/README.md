# Gmail Intelligence Agent

Personal, approval-gated Gmail intelligence platform on Google Cloud.

The system reads unread mail, classifies it with OpenAI or Gemini, and emails a consolidated report. Subscription and storage workflows only recommend cleanup. Archive, Trash, and unsubscribe stay disabled until you explicitly change operating mode.

## What this repository contains

- Terraform for Cloud Run, private Cloud SQL, Secret Manager, Scheduler, IAM, and monitoring
- n8n Community Edition deployment on Cloud Run
- Cloud SQL lifecycle controller that starts the database, runs a job, and stops it
- Provider-independent AI gateway
- Importable n8n workflows
- Tests, cost notes, and operating guides

## Default safety posture

- `DRY_RUN=true`
- `OPERATING_MODE=recommendation_only`
- Gmail OAuth starts with read-only scopes
- No automatic unsubscribe, archive, or deletion
- AI provider switching is configuration-only

## Quick start

1. Read [ARCHITECTURE.md](ARCHITECTURE.md), [COST_ESTIMATION.md](COST_ESTIMATION.md), and [SECURITY.md](SECURITY.md).
2. Follow [docs/GCP_SETUP.md](docs/GCP_SETUP.md).
3. Copy `infrastructure/terraform/terraform.tfvars.example` to an untracked tfvars file.
4. Run `./scripts/validate.sh`.
5. Review the Terraform plan. Do not apply until you approve paid resources.
6. After approval: `CONFIRM_DEPLOY=yes ./scripts/deploy.sh`.
7. Complete [docs/GMAIL_OAUTH_SETUP.md](docs/GMAIL_OAUTH_SETUP.md) and [docs/N8N_SETUP.md](docs/N8N_SETUP.md).

## Switch AI providers

Set `AI_PROVIDER=openai` or `AI_PROVIDER=gemini` on the controller Cloud Run service and make sure the matching Secret Manager key is populated. Workflows call `/v1/ai/*` and do not contain provider-specific branches. See [docs/AI_PROVIDER_CONFIGURATION.md](docs/AI_PROVIDER_CONFIGURATION.md).

## Local development

```bash
cp .env.example .env
docker compose -f docker/docker-compose.yml up --build
```

Local compose is for n8n and PostgreSQL. Cloud SQL start/stop is a GCP-only path.

## Manual configuration still required

- GCP project ID and billing
- Secret Manager API keys
- Google OAuth consent screen, client, test user, and n8n Gmail credential
- n8n owner account
- Workflow import and credential mapping
- `REPORT_RECIPIENT_EMAIL` and `CONTROLLER_BASE_URL`

## Cost

The design targets roughly $10–$15/month of GCP infrastructure by stopping Cloud SQL between runs. That target is not guaranteed. See [COST_ESTIMATION.md](COST_ESTIMATION.md).
