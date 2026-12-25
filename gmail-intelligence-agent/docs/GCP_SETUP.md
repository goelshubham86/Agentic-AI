# GCP setup

## Prerequisites

- Existing GCP project with billing enabled
- `gcloud`, Terraform, Docker, and Python 3.12+
- Permission to enable APIs and create Cloud Run, Cloud SQL, IAM, and Secret Manager resources

## Cloud Shell

```bash
gcloud auth login
gcloud config set project YOUR_PROJECT_ID
gcloud auth application-default login
```

Enable APIs if you want to do it before Terraform:

```bash
gcloud services enable \
  run.googleapis.com \
  sqladmin.googleapis.com \
  secretmanager.googleapis.com \
  cloudscheduler.googleapis.com \
  artifactregistry.googleapis.com \
  compute.googleapis.com \
  servicenetworking.googleapis.com \
  gmail.googleapis.com \
  monitoring.googleapis.com
```

Terraform also enables these APIs.

## Configure variables

```bash
cd infrastructure/terraform
cp terraform.tfvars.example terraform.tfvars
# edit project_id and optional alert/report emails
```

`terraform.tfvars` is gitignored.

## Validate without creating resources

```bash
./scripts/validate.sh
terraform -chdir=infrastructure/terraform plan -var-file=terraform.tfvars
```

Do not run `terraform apply` until you have reviewed [COST_ESTIMATION.md](../COST_ESTIMATION.md) and approved paid resources.
