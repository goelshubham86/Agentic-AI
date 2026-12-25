#!/usr/bin/env bash
set -euo pipefail

# Upload operator-supplied secrets. This script never prints secret values.

if [[ -z "${GCP_PROJECT_ID:-}" ]]; then
  echo "Set GCP_PROJECT_ID before running this script."
  exit 1
fi

PREFIX="${NAME_PREFIX:-gmail-intel}-${ENVIRONMENT:-dev}"

put_secret() {
  local secret_id="$1"
  local prompt="$2"
  local value
  read -r -s -p "$prompt: " value
  echo
  if [[ -z "$value" ]]; then
    echo "Skipping empty value for $secret_id"
    return
  fi
  printf '%s' "$value" | gcloud secrets versions add "$secret_id" --project="$GCP_PROJECT_ID" --data-file=-
  echo "Updated $secret_id"
}

echo "This will add new Secret Manager versions in project $GCP_PROJECT_ID."
echo "Existing versions remain available until you disable them."

put_secret "${PREFIX}-openai-api-key" "OpenAI API key"
put_secret "${PREFIX}-gemini-api-key" "Gemini API key"

read -r -p "Path to Google OAuth client JSON (blank to skip): " oauth_path
if [[ -n "${oauth_path}" ]]; then
  gcloud secrets versions add "${PREFIX}-google-oauth-client" --project="$GCP_PROJECT_ID" --data-file="$oauth_path"
  echo "Updated ${PREFIX}-google-oauth-client"
fi

echo "Done. Restart Cloud Run services if they were already deployed so they pick up latest secret versions."
