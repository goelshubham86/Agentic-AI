# Deployment

## Validate

```bash
./scripts/validate.sh
```

## Plan

```bash
./scripts/deploy.sh
```

Without `CONFIRM_DEPLOY=yes`, the script only initializes Terraform and prints a plan.

## Apply after approval

```bash
export ENVIRONMENT=dev
CONFIRM_DEPLOY=yes ./scripts/deploy.sh
```

The script:

1. Creates required APIs and Artifact Registry
2. Builds a `linux/amd64` controller image and pushes it to Artifact Registry
3. Applies Terraform
4. Sets `CONTROLLER_BASE_URL` on n8n

## After apply

1. Run `./scripts/configure_secrets.sh`
2. Open n8n and create the owner account
3. Configure Gmail OAuth
4. Import workflows and map credentials
5. Set `REPORT_RECIPIENT_EMAIL` on n8n
6. Keep Cloud SQL running until the first successful controller cycle, then confirm the controller stops it

## Destroy

```bash
./scripts/destroy.sh
CONFIRM_DESTROY=yes ./scripts/destroy.sh
```

Cloud SQL deletion protection is enabled for prod. Disable it only when you intend to destroy the database.

## Cloud Shell

The same commands work in Cloud Shell after cloning the repository and authenticating `gcloud`.
