variable "project_id" {
  description = "Google Cloud project ID."
  type        = string
}

variable "region" {
  description = "Primary GCP region for Cloud Run, Cloud Run functions, and Artifact Registry."
  type        = string
  default     = "asia-south1"
}

variable "firestore_location" {
  description = "Firestore Native mode location ID (must match region or multi-region)."
  type        = string
  default     = "asia-south1"
}

variable "environment" {
  description = "Deployment environment label (e.g. prod, dev)."
  type        = string
  default     = "prod"
}

variable "allowed_origins" {
  description = "Comma-separated list of allowed CORS origins for the Feedback API."
  type        = string
  default     = "https://example.web.app,https://example.firebaseapp.com,http://localhost:8000"
}

variable "dashboard_image" {
  description = "Fully qualified Artifact Registry image URI for the Cloud Run dashboard."
  type        = string
}

variable "alert_email" {
  description = "Email address for Cloud Monitoring alerts and billing budget notifications."
  type        = string
}

variable "website_hostname" {
  description = "Firebase Hosting hostname (without https://) for uptime monitoring."
  type        = string
  default     = "example.web.app"
}

variable "enable_ttl_policy" {
  description = "Enable native Firestore managed TTL policy (requires active billing account; see docs/DECISIONS.md ADR-003)."
  type        = bool
  default     = false
}

variable "create_isolation_test_db" {
  description = "Provision a secondary Firestore database to verify S1 database-level IAM denial."
  type        = bool
  default     = true
}

variable "billing_account_id" {
  description = "Optional GCP billing account ID (format 012345-6789AB-CDEF01) to create the USD 1 budget alert."
  type        = string
  default     = ""
}

