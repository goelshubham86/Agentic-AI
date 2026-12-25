#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TF_DIR="$ROOT/infrastructure/terraform"
ENVIRONMENT="${ENVIRONMENT:-dev}"
TFVARS="${TFVARS:-$TF_DIR/environments/${ENVIRONMENT}.tfvars}"

if [[ ! -f "$TFVARS" ]]; then
  echo "Missing $TFVARS. Copy the matching .example file and fill in values."
  exit 1
fi

if [[ "${CONFIRM_DEPLOY:-}" != "yes" ]]; then
  cat <<EOF
This script builds images and can create paid GCP resources.

Review COST_ESTIMATION.md first.
Re-run with CONFIRM_DEPLOY=yes after you approve deployment.

Planned steps:
  1. terraform init / plan
  2. create Artifact Registry if needed
  3. build and push the controller image
  4. terraform apply
  5. update n8n with CONTROLLER_BASE_URL

No apply will run until CONFIRM_DEPLOY=yes.
EOF
  terraform -chdir="$TF_DIR" init -input=false
  terraform -chdir="$TF_DIR" plan -var-file="$TFVARS"
  exit 0
fi

PROJECT_ID="$(awk -F= '/^project_id/ {gsub(/[ "]/,"",$2); print $2}' "$TFVARS")"
REGION="$(awk -F= '/^region/ {gsub(/[ "]/,"",$2); print $2}' "$TFVARS")"
REGION="${REGION:-us-central1}"
PREFIX="$(awk -F= '/^name_prefix/ {gsub(/[ "]/,"",$2); print $2}' "$TFVARS")"
PREFIX="${PREFIX:-gmail-intel}"
REPO="${REGION}-docker.pkg.dev/${PROJECT_ID}/${PREFIX}-${ENVIRONMENT}-containers"
IMAGE="${REPO}/controller:$(date +%Y%m%d%H%M%S)"

terraform -chdir="$TF_DIR" init -input=false
terraform -chdir="$TF_DIR" apply -var-file="$TFVARS" -target=google_project_service.required -target=google_artifact_registry_repository.containers -auto-approve

gcloud auth configure-docker "${REGION}-docker.pkg.dev" --quiet
docker build --platform linux/amd64 -f "$ROOT/controller/Dockerfile" -t "$IMAGE" -t "${REPO}/controller:latest" "$ROOT"
docker push "$IMAGE"
docker push "${REPO}/controller:latest"

terraform -chdir="$TF_DIR" apply -var-file="$TFVARS" -var="controller_image=${IMAGE}" -auto-approve

CONTROLLER_URL="$(terraform -chdir="$TF_DIR" output -raw controller_url)"
N8N_SERVICE="${PREFIX}-${ENVIRONMENT}-n8n"
gcloud run services update "$N8N_SERVICE" --region="$REGION" --project="$PROJECT_ID" \
  --update-env-vars "CONTROLLER_BASE_URL=${CONTROLLER_URL}"

echo "Deployment finished."
echo "n8n URL: $(terraform -chdir="$TF_DIR" output -raw n8n_url)"
echo "Complete n8n owner setup, OAuth, and workflow import next."
echo "Cloud SQL will keep running until the first controller execution stops it."
