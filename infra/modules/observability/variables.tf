variable "project_id" {
  description = "GCP project ID."
  type        = string
}

variable "region" {
  description = "GCP region."
  type        = string
}

variable "alert_email" {
  description = "Email address to receive Cloud Monitoring alerts."
  type        = string
}

variable "function_name" {
  description = "Feedback API Cloud Run function name."
  type        = string
}

variable "run_service_name" {
  description = "Ops Dashboard Cloud Run service name."
  type        = string
}

variable "website_hostname" {
  description = "Firebase Hosting hostname (no scheme) for uptime check."
  type        = string
}

variable "dashboard_hostname" {
  description = "Cloud Run dashboard hostname (no scheme) for health check."
  type        = string
}

variable "billing_account_id" {
  description = "Optional GCP billing account ID for USD 1 budget alert."
  type        = string
  default     = ""
}

