variable "project_id" {
  description = "GCP project ID."
  type        = string
}

variable "region" {
  description = "GCP region."
  type        = string
}

variable "environment" {
  description = "Environment label."
  type        = string
}

variable "image_uri" {
  description = "Container image URI stored in Artifact Registry."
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

