locals {
  db_private_ip = google_sql_database_instance.postgres.private_ip_address
}

resource "google_cloud_run_v2_service" "n8n" {
  name     = "${local.name}-n8n"
  location = var.region
  ingress  = "INGRESS_TRAFFIC_ALL"
  labels   = local.labels

  template {
    service_account                  = google_service_account.n8n.email
    timeout                          = "3600s"
    max_instance_request_concurrency = 20

    scaling {
      min_instance_count = 0
      max_instance_count = var.n8n_max_instances
    }

    vpc_access {
      egress = "ALL_TRAFFIC"
      network_interfaces {
        network    = google_compute_network.vpc.name
        subnetwork = google_compute_subnetwork.run.name
      }
    }

    containers {
      image = var.n8n_image
      name  = "n8n"

      ports {
        container_port = 5678
      }

      resources {
        limits = {
          cpu    = var.n8n_cpu
          memory = var.n8n_memory
        }
        cpu_idle          = false
        startup_cpu_boost = true
      }

      env {
        name  = "N8N_PORT"
        value = "5678"
      }
      env {
        name  = "N8N_PROTOCOL"
        value = "https"
      }
      env {
        name  = "N8N_ENDPOINT_HEALTH"
        value = "health"
      }
      env {
        name  = "N8N_BLOCK_ENV_ACCESS_IN_NODE"
        value = "false"
      }
      env {
        name  = "GENERIC_TIMEZONE"
        value = var.timezone
      }
      env {
        name  = "TZ"
        value = var.timezone
      }
      env {
        name  = "DB_TYPE"
        value = "postgresdb"
      }
      env {
        name  = "DB_POSTGRESDB_HOST"
        value = local.db_private_ip
      }
      env {
        name  = "DB_POSTGRESDB_PORT"
        value = "5432"
      }
      env {
        name  = "DB_POSTGRESDB_DATABASE"
        value = var.db_name
      }
      env {
        name  = "DB_POSTGRESDB_USER"
        value = var.db_user
      }
      env {
        name  = "DB_POSTGRESDB_SCHEMA"
        value = "public"
      }
      env {
        name  = "DB_POSTGRESDB_SSL_ENABLED"
        value = "true"
      }
      env {
        name  = "DB_POSTGRESDB_SSL_REJECT_UNAUTHORIZED"
        value = "false"
      }
      env {
        name  = "DB_POSTGRESDB_POOL_SIZE"
        value = "2"
      }
      env {
        name  = "EXECUTIONS_DATA_PRUNE"
        value = "true"
      }
      env {
        name  = "EXECUTIONS_DATA_MAX_AGE"
        value = "168"
      }
      env {
        name  = "N8N_DIAGNOSTICS_ENABLED"
        value = "false"
      }
      env {
        name  = "N8N_PERSONALIZATION_ENABLED"
        value = "false"
      }
      env {
        name  = "N8N_HIRING_BANNER_ENABLED"
        value = "false"
      }
      env {
        name  = "QUEUE_HEALTH_CHECK_ACTIVE"
        value = "true"
      }
      env {
        name  = "AI_PROVIDER"
        value = var.ai_provider
      }
      env {
        name  = "DRY_RUN"
        value = tostring(var.dry_run)
      }
      env {
        name  = "OPERATING_MODE"
        value = var.operating_mode
      }
      env {
        name  = "REPORT_RECIPIENT_EMAIL"
        value = var.report_recipient_email
      }
      env {
        name  = "CONTROLLER_BASE_URL"
        value = var.controller_base_url
      }
      env {
        name = "DB_POSTGRESDB_PASSWORD"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.db_password.secret_id
            version = "latest"
          }
        }
      }
      env {
        name = "N8N_ENCRYPTION_KEY"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.n8n_encryption_key.secret_id
            version = "latest"
          }
        }
      }
      env {
        name = "WEBHOOK_AUTH_SECRET"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.webhook_auth_secret.secret_id
            version = "latest"
          }
        }
      }

      startup_probe {
        http_get {
          path = "/health"
          port = 5678
        }
        initial_delay_seconds = 10
        period_seconds        = 10
        failure_threshold     = 18
        timeout_seconds       = 5
      }

      liveness_probe {
        http_get {
          path = "/health"
          port = 5678
        }
        period_seconds    = 30
        timeout_seconds   = 5
        failure_threshold = 3
      }
    }
  }

  depends_on = [
    google_project_service.required,
    google_secret_manager_secret_version.db_password,
    google_secret_manager_secret_version.n8n_encryption_key,
    google_sql_database.n8n,
    google_sql_user.n8n,
    google_compute_router_nat.run,
  ]
}

resource "google_cloud_run_v2_service" "controller" {
  name     = "${local.name}-controller"
  location = var.region
  ingress  = "INGRESS_TRAFFIC_ALL"
  labels   = local.labels

  template {
    service_account                  = google_service_account.controller.email
    timeout                          = "${var.controller_timeout_seconds}s"
    max_instance_request_concurrency = 10

    scaling {
      min_instance_count = 0
      max_instance_count = 2
    }

    vpc_access {
      egress = "ALL_TRAFFIC"
      network_interfaces {
        network    = google_compute_network.vpc.name
        subnetwork = google_compute_subnetwork.run.name
      }
    }

    containers {
      image = local.controller_image
      name  = "controller"

      ports {
        container_port = 8080
      }

      resources {
        limits = {
          cpu    = var.controller_cpu
          memory = var.controller_memory
        }
        cpu_idle          = false
        startup_cpu_boost = true
      }

      env {
        name  = "GCP_PROJECT_ID"
        value = var.project_id
      }
      env {
        name  = "GCP_REGION"
        value = var.region
      }
      env {
        name  = "CLOUD_SQL_INSTANCE"
        value = google_sql_database_instance.postgres.name
      }
      env {
        name  = "DB_HOST"
        value = local.db_private_ip
      }
      env {
        name  = "DB_PORT"
        value = "5432"
      }
      env {
        name  = "DB_NAME"
        value = var.db_name
      }
      env {
        name  = "DB_USER"
        value = var.db_user
      }
      env {
        name  = "APP_DB_SCHEMA"
        value = "gmail_intel"
      }
      env {
        name  = "N8N_BASE_URL"
        value = google_cloud_run_v2_service.n8n.uri
      }
      env {
        name  = "CONTROLLER_AUDIENCE"
        value = var.controller_base_url
      }
      env {
        name  = "SCHEDULER_SERVICE_ACCOUNT"
        value = google_service_account.scheduler.email
      }
      env {
        name  = "CONTROLLER_STATE_BUCKET"
        value = google_storage_bucket.controller_state.name
      }
      env {
        name  = "BACKUP_BUCKET"
        value = google_storage_bucket.backups.name
      }
      env {
        name  = "AI_PROVIDER"
        value = var.ai_provider
      }
      env {
        name  = "AI_MODEL"
        value = var.ai_model
      }
      env {
        name  = "AI_TEMPERATURE"
        value = tostring(var.ai_temperature)
      }
      env {
        name  = "AI_MAX_OUTPUT_TOKENS"
        value = tostring(var.ai_max_output_tokens)
      }
      env {
        name  = "AI_REQUEST_TIMEOUT"
        value = tostring(var.ai_request_timeout)
      }
      env {
        name  = "AI_RETRY_COUNT"
        value = tostring(var.ai_retry_count)
      }
      env {
        name  = "AI_FALLBACK_ENABLED"
        value = "false"
      }
      env {
        name  = "DRY_RUN"
        value = tostring(var.dry_run)
      }
      env {
        name  = "OPERATING_MODE"
        value = var.operating_mode
      }
      env {
        name  = "CLOUD_SQL_START_TIMEOUT_SECONDS"
        value = tostring(var.cloud_sql_start_timeout_seconds)
      }
      env {
        name  = "CLOUD_SQL_POLL_INTERVAL_SECONDS"
        value = tostring(var.cloud_sql_poll_interval_seconds)
      }
      env {
        name  = "WORKFLOW_TIMEOUT_SECONDS"
        value = tostring(var.workflow_timeout_seconds)
      }
      env {
        name  = "MAX_DB_RUNTIME_SECONDS"
        value = tostring(var.max_db_runtime_seconds)
      }
      env {
        name  = "KEEP_CLOUD_SQL_RUNNING"
        value = tostring(var.keep_cloud_sql_running)
      }
      env {
        name  = "TIMEZONE"
        value = var.timezone
      }
      env {
        name  = "MAILBOX_ID"
        value = "shubham007"
      }
      env {
        name  = "FIRESTORE_DATABASE"
        value = "(default)"
      }
      env {
        name = "DB_PASSWORD"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.db_password.secret_id
            version = "latest"
          }
        }
      }
      env {
        name = "WEBHOOK_AUTH_SECRET"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.webhook_auth_secret.secret_id
            version = "latest"
          }
        }
      }
      env {
        name = "APPROVAL_SCREEN_SECRET"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.approval_screen_secret.secret_id
            version = "latest"
          }
        }
      }
      env {
        name = "OPENAI_API_KEY"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.openai_api_key.secret_id
            version = "latest"
          }
        }
      }
      env {
        name = "GEMINI_API_KEY"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.gemini_api_key.secret_id
            version = "latest"
          }
        }
      }

      startup_probe {
        http_get {
          path = "/health"
          port = 8080
        }
        initial_delay_seconds = 2
        period_seconds        = 5
        failure_threshold     = 12
        timeout_seconds       = 3
      }
    }
  }

  depends_on = [
    google_project_service.required,
    google_secret_manager_secret_version.openai_api_key_placeholder,
    google_secret_manager_secret_version.gemini_api_key_placeholder,
    google_cloud_run_v2_service.n8n,
    google_compute_router_nat.run,
  ]
}

# n8n UI uses n8n's own owner authentication. Cloud Run remains reachable so
# the browser and authenticated webhooks can connect. Administration still
# requires the n8n owner account created on first launch.
resource "google_cloud_run_v2_service_iam_member" "n8n_public_invoker" {
  name     = google_cloud_run_v2_service.n8n.name
  location = var.region
  role     = "roles/run.invoker"
  member   = "allUsers"
}

# The controller is reachable by n8n for AI gateway calls. /run and /watchdog
# still require a Google OIDC token from Cloud Scheduler. AI routes require
# the webhook secret.
resource "google_cloud_run_v2_service_iam_member" "controller_public_invoker" {
  name     = google_cloud_run_v2_service.controller.name
  location = var.region
  role     = "roles/run.invoker"
  member   = "allUsers"
}
