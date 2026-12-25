variable "project_id" {
  description = "Existing GCP project ID with billing enabled."
  type        = string
}

variable "region" {
  description = "GCP region for all regional resources."
  type        = string
  default     = "us-central1"
}

variable "environment" {
  description = "Deployment environment name: dev or prod."
  type        = string
  default     = "dev"

  validation {
    condition     = contains(["dev", "prod"], var.environment)
    error_message = "environment must be either dev or prod."
  }
}

variable "name_prefix" {
  description = "Prefix applied to resource names."
  type        = string
  default     = "gmail-intel"
}

variable "timezone" {
  description = "Scheduler and application timezone."
  type        = string
  default     = "America/Chicago"
}

variable "n8n_image" {
  description = "Pinned n8n Community Edition image."
  type        = string
  default     = "n8nio/n8n:3.7.5"
}

variable "controller_image" {
  description = "Lifecycle controller / AI gateway image. Leave empty to use a placeholder until the image is pushed."
  type        = string
  default     = ""
}

variable "controller_base_url" {
  description = "Public controller URL passed to n8n. Set after the controller service exists to avoid a Cloud Run dependency cycle."
  type        = string
  default     = ""
}

variable "n8n_cpu" {
  description = "Cloud Run CPU for n8n."
  type        = string
  default     = "1"
}

variable "n8n_memory" {
  description = "Cloud Run memory for n8n. 2Gi is the safer default; 1Gi is the cost-target option."
  type        = string
  default     = "2Gi"
}

variable "n8n_max_instances" {
  description = "Maximum n8n Cloud Run instances. Keep at 1 for a personal mailbox."
  type        = number
  default     = 1
}

variable "controller_cpu" {
  description = "Cloud Run CPU for the lifecycle controller."
  type        = string
  default     = "1"
}

variable "controller_memory" {
  description = "Cloud Run memory for the lifecycle controller."
  type        = string
  default     = "512Mi"
}

variable "controller_timeout_seconds" {
  description = "Cloud Run request timeout for the controller. Maximum is 3600."
  type        = number
  default     = 3600
}

variable "cloud_sql_tier" {
  description = "Cloud SQL machine tier. db-f1-micro is the cost target; db-g1-small is safer for n8n."
  type        = string
  default     = "db-f1-micro"
}

variable "cloud_sql_disk_size_gb" {
  description = "Cloud SQL disk size in GB."
  type        = number
  default     = 10
}

variable "cloud_sql_disk_type" {
  description = "Cloud SQL disk type. PD_HDD is cheaper; PD_SSD is faster."
  type        = string
  default     = "PD_HDD"
}

variable "cloud_sql_availability_type" {
  description = "ZONAL is sufficient for a personal, cost-optimized deployment."
  type        = string
  default     = "ZONAL"
}

variable "cloud_sql_backup_enabled" {
  description = "Enable automated Cloud SQL backups."
  type        = bool
  default     = true
}

variable "cloud_sql_deletion_protection" {
  description = "Protect Cloud SQL from accidental Terraform destroy."
  type        = bool
  default     = true
}

variable "db_name" {
  description = "PostgreSQL database name used by n8n."
  type        = string
  default     = "n8n"
}

variable "db_user" {
  description = "PostgreSQL application user."
  type        = string
  default     = "n8n"
}

variable "vpc_subnet_cidr" {
  description = "CIDR for the Cloud Run Direct VPC egress subnet."
  type        = string
  default     = "10.10.0.0/24"
}

variable "private_service_cidr_prefix" {
  description = "Prefix length for the private services access range used by Cloud SQL."
  type        = number
  default     = 16
}

variable "ai_provider" {
  description = "Active AI provider: openai or gemini."
  type        = string
  default     = "openai"

  validation {
    condition     = contains(["openai", "gemini"], var.ai_provider)
    error_message = "ai_provider must be openai or gemini."
  }
}

variable "ai_model" {
  description = "Optional model override. Empty uses the provider default."
  type        = string
  default     = ""
}

variable "ai_temperature" {
  type    = number
  default = 0.1
}

variable "ai_max_output_tokens" {
  type    = number
  default = 2048
}

variable "ai_request_timeout" {
  type    = number
  default = 60
}

variable "ai_retry_count" {
  type    = number
  default = 3
}

variable "dry_run" {
  description = "When true, Gmail cleanup actions are never executed."
  type        = bool
  default     = true
}

variable "operating_mode" {
  description = "recommendation_only or approval_enabled."
  type        = string
  default     = "recommendation_only"
}

variable "report_recipient_email" {
  description = "Gmail address that receives reports. Leave empty until configured."
  type        = string
  default     = ""
}

variable "intelligence_schedule" {
  description = "Cron for unread email intelligence. Default every 8 hours."
  type        = string
  default     = "0 */8 * * *"
}

variable "subscription_schedule" {
  description = "Cron for daily subscription analysis."
  type        = string
  default     = "0 7 * * *"
}

variable "storage_schedule" {
  description = "Cron for weekly storage analysis. Default Sunday 08:00."
  type        = string
  default     = "0 8 * * 0"
}

variable "watchdog_schedule" {
  description = "Cron for Cloud SQL runtime watchdog."
  type        = string
  default     = "15 * * * *"
}

variable "cloud_sql_start_timeout_seconds" {
  type    = number
  default = 600
}

variable "cloud_sql_poll_interval_seconds" {
  type    = number
  default = 10
}

variable "workflow_timeout_seconds" {
  type    = number
  default = 2700
}

variable "max_db_runtime_seconds" {
  type    = number
  default = 3600
}

variable "keep_cloud_sql_running" {
  description = "Temporary debug switch. When true, jobs leave Cloud SQL running and the watchdog still enforces MAX_DB_RUNTIME_SECONDS."
  type        = bool
  default     = false
}

variable "backup_retention_days" {
  description = "Cloud Storage backup object retention."
  type        = number
  default     = 14
}

variable "alert_email" {
  description = "Optional email for monitoring alerts. Leave empty to skip notification channel creation."
  type        = string
  default     = ""
}

variable "enable_monitoring_alerts" {
  type    = bool
  default = true
}

variable "labels" {
  description = "Labels applied to supported resources."
  type        = map(string)
  default = {
    app = "gmail-intelligence"
  }
}
