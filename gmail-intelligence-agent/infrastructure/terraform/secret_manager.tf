resource "random_id" "n8n_encryption_key" {
  byte_length = 32
}

resource "random_id" "webhook_auth_secret" {
  byte_length = 32
}

resource "google_secret_manager_secret" "n8n_encryption_key" {
  secret_id = "${local.name}-n8n-encryption-key"
  labels    = local.labels

  replication {
    auto {}
  }

  depends_on = [google_project_service.required]
}

resource "google_secret_manager_secret_version" "n8n_encryption_key" {
  secret      = google_secret_manager_secret.n8n_encryption_key.id
  secret_data = random_id.n8n_encryption_key.b64_std

  lifecycle {
    ignore_changes = [secret_data]
  }
}

resource "google_secret_manager_secret" "db_password" {
  secret_id = "${local.name}-db-password"
  labels    = local.labels

  replication {
    auto {}
  }

  depends_on = [google_project_service.required]
}

resource "google_secret_manager_secret_version" "db_password" {
  secret      = google_secret_manager_secret.db_password.id
  secret_data = random_password.db_password.result
}

resource "google_secret_manager_secret" "webhook_auth_secret" {
  secret_id = "${local.name}-webhook-auth-secret"
  labels    = local.labels

  replication {
    auto {}
  }

  depends_on = [google_project_service.required]
}

resource "google_secret_manager_secret_version" "webhook_auth_secret" {
  secret      = google_secret_manager_secret.webhook_auth_secret.id
  secret_data = random_id.webhook_auth_secret.b64_std

  lifecycle {
    ignore_changes = [secret_data]
  }
}

resource "google_secret_manager_secret" "openai_api_key" {
  secret_id = "${local.name}-openai-api-key"
  labels    = local.labels

  replication {
    auto {}
  }

  depends_on = [google_project_service.required]
}

resource "google_secret_manager_secret" "gemini_api_key" {
  secret_id = "${local.name}-gemini-api-key"
  labels    = local.labels

  replication {
    auto {}
  }

  depends_on = [google_project_service.required]
}

resource "random_id" "approval_screen_secret" {
  byte_length = 24
}

resource "google_secret_manager_secret" "approval_screen_secret" {
  secret_id = "${local.name}-approval-screen-secret"
  labels    = local.labels

  replication {
    auto {}
  }

  depends_on = [google_project_service.required]
}

resource "google_secret_manager_secret_version" "approval_screen_secret" {
  secret      = google_secret_manager_secret.approval_screen_secret.id
  secret_data = random_id.approval_screen_secret.b64_std

  lifecycle {
    ignore_changes = [secret_data]
  }
}

resource "google_secret_manager_secret" "google_oauth_client" {
  secret_id = "${local.name}-google-oauth-client"
  labels    = local.labels

  replication {
    auto {}
  }

  depends_on = [google_project_service.required]
}

# Placeholder versions so Cloud Run can reference secrets before the operator
# uploads real API keys. configure_secrets.sh replaces these values.
resource "google_secret_manager_secret_version" "openai_api_key_placeholder" {
  secret      = google_secret_manager_secret.openai_api_key.id
  secret_data = "REPLACE_ME"

  lifecycle {
    ignore_changes = [secret_data]
  }
}

resource "google_secret_manager_secret_version" "gemini_api_key_placeholder" {
  secret      = google_secret_manager_secret.gemini_api_key.id
  secret_data = "REPLACE_ME"

  lifecycle {
    ignore_changes = [secret_data]
  }
}

resource "google_secret_manager_secret_version" "google_oauth_client_placeholder" {
  secret      = google_secret_manager_secret.google_oauth_client.id
  secret_data = jsonencode({ client_id = "REPLACE_ME", client_secret = "REPLACE_ME" })

  lifecycle {
    ignore_changes = [secret_data]
  }
}
