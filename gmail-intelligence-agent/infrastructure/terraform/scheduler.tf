resource "google_cloud_scheduler_job" "intelligence" {
  name             = "${local.name}-intelligence"
  description      = "Every 8 hours: start Cloud SQL, run Gmail intelligence, stop Cloud SQL"
  schedule         = var.intelligence_schedule
  time_zone        = var.timezone
  region           = var.region
  attempt_deadline = "1800s"

  retry_config {
    retry_count = 1
  }

  http_target {
    http_method = "POST"
    uri         = "${google_cloud_run_v2_service.controller.uri}/run"
    body        = base64encode(jsonencode({ job = "intelligence" }))
    headers = {
      "Content-Type" = "application/json"
    }

    oidc_token {
      service_account_email = google_service_account.scheduler.email
      audience              = google_cloud_run_v2_service.controller.uri
    }
  }

  depends_on = [google_project_service.required]
}

resource "google_cloud_scheduler_job" "subscriptions" {
  name             = "${local.name}-subscriptions"
  description      = "Daily subscription intelligence"
  schedule         = var.subscription_schedule
  time_zone        = var.timezone
  region           = var.region
  attempt_deadline = "1800s"

  retry_config {
    retry_count = 1
  }

  http_target {
    http_method = "POST"
    uri         = "${google_cloud_run_v2_service.controller.uri}/run"
    body        = base64encode(jsonencode({ job = "subscriptions" }))
    headers = {
      "Content-Type" = "application/json"
    }

    oidc_token {
      service_account_email = google_service_account.scheduler.email
      audience              = google_cloud_run_v2_service.controller.uri
    }
  }

  depends_on = [google_project_service.required]
}

resource "google_cloud_scheduler_job" "storage" {
  name             = "${local.name}-storage"
  description      = "Weekly storage optimization analysis"
  schedule         = var.storage_schedule
  time_zone        = var.timezone
  region           = var.region
  attempt_deadline = "1800s"

  retry_config {
    retry_count = 1
  }

  http_target {
    http_method = "POST"
    uri         = "${google_cloud_run_v2_service.controller.uri}/run"
    body        = base64encode(jsonencode({ job = "storage" }))
    headers = {
      "Content-Type" = "application/json"
    }

    oidc_token {
      service_account_email = google_service_account.scheduler.email
      audience              = google_cloud_run_v2_service.controller.uri
    }
  }

  depends_on = [google_project_service.required]
}

resource "google_cloud_scheduler_job" "watchdog" {
  name             = "${local.name}-watchdog"
  description      = "Stop Cloud SQL if it exceeds the maximum runtime safeguard"
  schedule         = var.watchdog_schedule
  time_zone        = var.timezone
  region           = var.region
  attempt_deadline = "180s"

  retry_config {
    retry_count = 1
  }

  http_target {
    http_method = "POST"
    uri         = "${google_cloud_run_v2_service.controller.uri}/watchdog"
    body        = base64encode(jsonencode({ job = "watchdog" }))
    headers = {
      "Content-Type" = "application/json"
    }

    oidc_token {
      service_account_email = google_service_account.scheduler.email
      audience              = google_cloud_run_v2_service.controller.uri
    }
  }

  depends_on = [google_project_service.required]
}

resource "google_cloud_scheduler_job" "approvals" {
  name             = "${local.name}-approvals"
  description      = "Process recorded Gmail cleanup approvals"
  schedule         = "30 8 * * *"
  time_zone        = var.timezone
  region           = var.region
  attempt_deadline = "1800s"
  paused           = true

  retry_config {
    retry_count = 0
  }

  http_target {
    http_method = "POST"
    uri         = "${google_cloud_run_v2_service.controller.uri}/run"
    body        = base64encode(jsonencode({ job = "approvals" }))
    headers = {
      "Content-Type" = "application/json"
    }

    oidc_token {
      service_account_email = google_service_account.scheduler.email
      audience              = google_cloud_run_v2_service.controller.uri
    }
  }

  depends_on = [google_project_service.required]
}
