resource "google_storage_bucket" "backups" {
  name                        = "${var.project_id}-${local.name}-backups"
  location                    = var.region
  uniform_bucket_level_access = true
  force_destroy               = var.environment == "dev"
  labels                      = local.labels

  versioning {
    enabled = true
  }

  lifecycle_rule {
    condition {
      age = var.backup_retention_days
    }
    action {
      type = "Delete"
    }
  }

  public_access_prevention = "enforced"

  depends_on = [google_project_service.required]
}

resource "google_storage_bucket" "controller_state" {
  name                        = "${var.project_id}-${local.name}-controller-state"
  location                    = var.region
  uniform_bucket_level_access = true
  force_destroy               = var.environment == "dev"
  labels                      = local.labels

  versioning {
    enabled = false
  }

  public_access_prevention = "enforced"

  depends_on = [google_project_service.required]
}
