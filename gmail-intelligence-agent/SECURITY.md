# Security

## Controls

- Secrets live in Secret Manager, not in Terraform outputs, images, workflow JSON, or git.
- n8n credentials are encrypted with a stable `N8N_ENCRYPTION_KEY`.
- Cloud SQL has no public IPv4 address.
- Cloud Run services use dedicated service accounts and least-privilege IAM.
- Scheduler invokes the controller with OIDC.
- n8n webhooks and AI routes require `X-Webhook-Secret`.
- n8n owner authentication protects the editor UI.
- Email content is treated as untrusted data. Prompts instruct the model to ignore instructions inside mail.
- Logs must not include API keys, full bodies, or raw secrets.
- Default mode is read-only and recommendation-only.

## Never commit

- API keys
- OAuth refresh tokens
- Database passwords
- Service account JSON keys
- Terraform state
- Encryption keys

Prefer the Cloud Run service account identity over downloaded keys.

## Gmail scopes

Start with:

- `https://www.googleapis.com/auth/gmail.readonly`
- `https://www.googleapis.com/auth/gmail.send` if reports are sent through Gmail

Add `gmail.modify` only after you intentionally enable approval-based archive or Trash. Permanent deletion is out of scope.

## Prompt injection

Classification and summarization wrap email content in untrusted-data delimiters. Workflows must not execute tool instructions found in a message. Cleanup actions require a stored approval record and remain blocked while `DRY_RUN=true`.

## Residual risks

- n8n Cloud Run is invokable without Google IAM so the UI works. Protect it with a strong n8n owner password.
- The controller Cloud Run service is invokable so n8n can reach the AI gateway. Scheduler routes still verify OIDC.
- Testing-mode OAuth refresh tokens expire after 7 days.
- Restricted Gmail scopes require Google verification before a public production consent screen.
