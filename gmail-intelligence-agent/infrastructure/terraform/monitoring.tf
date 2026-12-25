resource "google_logging_metric" "controller_failures" {
  name   = "${local.name}-controller-failures"
  filter = <<-EOT
    resource.type="cloud_run_revision"
    resource.labels.service_name="${google_cloud_run_v2_service.controller.name}"
    severity>=ERROR
  EOT

  metric_descriptor {
    metric_kind = "DELTA"
    value_type  = "INT64"
  }
}

resource "google_logging_metric" "sql_left_running" {
  name   = "${local.name}-sql-left-running"
  filter = <<-EOT
    resource.type="cloud_run_revision"
    resource.labels.service_name="${google_cloud_run_v2_service.controller.name}"
    jsonPayload.event="cloud_sql_left_running"
  EOT

  metric_descriptor {
    metric_kind = "DELTA"
    value_type  = "INT64"
  }
}

resource "google_monitoring_notification_channel" "email" {
  count        = var.alert_email != "" ? 1 : 0
  display_name = "${local.name}-alerts"
  type         = "email"

  labels = {
    email_address = var.alert_email
  }
}

resource "google_monitoring_alert_policy" "controller_errors" {
  count        = var.enable_monitoring_alerts ? 1 : 0
  display_name = "${local.name} controller errors"
  combiner     = "OR"

  conditions {
    display_name = "Controller error logs"

    condition_threshold {
      filter          = "metric.type=\"logging.googleapis.com/user/${google_logging_metric.controller_failures.name}\" AND resource.type=\"cloud_run_revision\""
      comparison      = "COMPARISON_GT"
      threshold_value = 0
      duration        = "0s"

      aggregations {
        alignment_period   = "300s"
        per_series_aligner = "ALIGN_DELTA"
      }
    }
  }

  notification_channels = var.alert_email != "" ? [google_monitoring_notification_channel.email[0].id] : []

  depends_on = [google_logging_metric.controller_failures]
}

resource "google_monitoring_alert_policy" "sql_runtime" {
  count        = var.enable_monitoring_alerts ? 1 : 0
  display_name = "${local.name} Cloud SQL left running"
  combiner     = "OR"

  conditions {
    display_name = "Cloud SQL not stopped after execution"

    condition_threshold {
      filter          = "metric.type=\"logging.googleapis.com/user/${google_logging_metric.sql_left_running.name}\" AND resource.type=\"cloud_run_revision\""
      comparison      = "COMPARISON_GT"
      threshold_value = 0
      duration        = "0s"

      aggregations {
        alignment_period   = "300s"
        per_series_aligner = "ALIGN_DELTA"
      }
    }
  }

  notification_channels = var.alert_email != "" ? [google_monitoring_notification_channel.email[0].id] : []

  depends_on = [google_logging_metric.sql_left_running]
}

resource "google_monitoring_alert_policy" "n8n_unavailable" {
  count        = var.enable_monitoring_alerts ? 1 : 0
  display_name = "${local.name} n8n 5xx"
  combiner     = "OR"

  conditions {
    display_name = "n8n Cloud Run 5xx responses"

    condition_threshold {
      filter          = "resource.type=\"cloud_run_revision\" AND resource.labels.service_name=\"${google_cloud_run_v2_service.n8n.name}\" AND metric.type=\"run.googleapis.com/request_count\" AND metric.labels.response_code_class=\"5xx\""
      comparison      = "COMPARISON_GT"
      threshold_value = 3
      duration        = "300s"

      aggregations {
        alignment_period   = "300s"
        per_series_aligner = "ALIGN_RATE"
      }
    }
  }

  notification_channels = var.alert_email != "" ? [google_monitoring_notification_channel.email[0].id] : []
}
