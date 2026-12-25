resource "google_artifact_registry_repository" "containers" {
  location      = var.region
  repository_id = "${local.name}-containers"
  description   = "Container images for n8n controller and optional mirrored n8n image"
  format        = "DOCKER"
  labels        = local.labels

  depends_on = [google_project_service.required]
}
