output "project_id" {
  value = var.project_id
}

output "region" {
  value = var.region
}

output "n8n_url" {
  description = "n8n Cloud Run URL. Complete owner setup immediately after first launch."
  value       = google_cloud_run_v2_service.n8n.uri
}

output "controller_url" {
  description = "Lifecycle controller URL. Invoked by Cloud Scheduler with OIDC."
  value       = google_cloud_run_v2_service.controller.uri
}

output "cloud_sql_instance" {
  value = google_sql_database_instance.postgres.name
}

output "cloud_sql_connection_name" {
  value = google_sql_database_instance.postgres.connection_name
}

output "cloud_sql_private_ip" {
  value = google_sql_database_instance.postgres.private_ip_address
}

output "artifact_registry_repository" {
  value = google_artifact_registry_repository.containers.repository_id
}

output "controller_image" {
  value = local.controller_image
}

output "backup_bucket" {
  value = google_storage_bucket.backups.name
}

output "controller_state_bucket" {
  value = google_storage_bucket.controller_state.name
}

output "n8n_service_account" {
  value = google_service_account.n8n.email
}

output "controller_service_account" {
  value = google_service_account.controller.email
}

output "scheduler_service_account" {
  value = google_service_account.scheduler.email
}

output "secret_ids" {
  description = "Secret Manager secret IDs. Values are never exported."
  value = {
    n8n_encryption_key  = google_secret_manager_secret.n8n_encryption_key.secret_id
    db_password         = google_secret_manager_secret.db_password.secret_id
    webhook_auth_secret = google_secret_manager_secret.webhook_auth_secret.secret_id
    openai_api_key      = google_secret_manager_secret.openai_api_key.secret_id
    gemini_api_key      = google_secret_manager_secret.gemini_api_key.secret_id
    google_oauth_client = google_secret_manager_secret.google_oauth_client.secret_id
    approval_screen_secret = google_secret_manager_secret.approval_screen_secret.secret_id
  }
}

output "approval_screen_url" {
  description = "Password-protected recommendation approval screen."
  value       = "${google_cloud_run_v2_service.controller.uri}/approvals"
}

output "oauth_redirect_uri_hint" {
  description = "Authorized redirect URI to register on the Google OAuth client after n8n is deployed."
  value       = "${google_cloud_run_v2_service.n8n.uri}/rest/oauth2-credential/callback"
}
