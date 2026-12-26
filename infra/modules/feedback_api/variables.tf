variable "project_id" {
  description = "GCP project ID."
  type        = string
}

variable "region" {
  description = "GCP region for the Cloud Run function."
  type        = string
}

variable "environment" {
  description = "Environment label."
  type        = string
}

variable "allowed_origins" {
  description = "Comma-separated allowed CORS origins."
  type        = string
}

variable "source_dir" {
  description = "Local directory containing the Feedback API source files."
  type        = string
}

variable "firestore_db_name" {
  description = "Target Firestore database name."
  type        = string
  default     = "(default)"
}

variable "labels" {
  description = "Common resource labels."
  type        = map(string)
  default     = {}
}

