variable "project_id" {
  description = "GCP project ID."
  type        = string
}

variable "location_id" {
  description = "Firestore Native mode location ID."
  type        = string
}

variable "enable_ttl_policy" {
  description = "Enable native Firestore managed TTL policy (requires active billing account)."
  type        = bool
  default     = false
}

variable "create_isolation_test_db" {
  description = "Create a second Firestore database for S1 database-level IAM denial testing."
  type        = bool
  default     = true
}

