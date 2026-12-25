#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TF_DIR="$ROOT/infrastructure/terraform"
ENVIRONMENT="${ENVIRONMENT:-dev}"
TFVARS="${TFVARS:-$TF_DIR/environments/${ENVIRONMENT}.tfvars}"

if [[ "${CONFIRM_DESTROY:-}" != "yes" ]]; then
  echo "Refusing to destroy infrastructure without CONFIRM_DESTROY=yes"
  terraform -chdir="$TF_DIR" plan -destroy -var-file="$TFVARS"
  exit 0
fi

echo "Destroying Gmail intelligence infrastructure. Cloud SQL deletion protection may need to be disabled first."
terraform -chdir="$TF_DIR" destroy -var-file="$TFVARS"
