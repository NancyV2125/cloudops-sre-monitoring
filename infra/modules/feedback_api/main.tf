# Dedicated least-privilege service account for the Feedback API
resource "google_service_account" "feedback_api" {
  account_id   = "sa-feedback-api"
  display_name = "CloudOps Feedback API Runtime SA"
  project      = var.project_id
}

# Restrict Firestore access to ONLY the target database using an IAM condition.
# Firestore IAM does not support per-collection scoping (documented in ADR-004).
resource "google_project_iam_member" "feedback_firestore_user" {
  project = var.project_id
  role    = "roles/datastore.user"
  member  = "serviceAccount:${google_service_account.feedback_api.email}"

  condition {
    title       = "OnlyPrimaryFirestoreDatabase"
    description = "Allow Feedback API access strictly to the primary Firestore database."
    expression  = "resource.name.startsWith(\"projects/${var.project_id}/databases/${var.firestore_db_name}\")"
  }
}

resource "google_project_iam_member" "feedback_log_writer" {
  project = var.project_id
  role    = "roles/logging.logWriter"
  member  = "serviceAccount:${google_service_account.feedback_api.email}"
}

# Random cryptographic salt stored in Secret Manager (never committed to Git)
resource "random_password" "ip_hash_salt" {
  length  = 32
  special = false
}

resource "google_secret_manager_secret" "ip_hash_salt" {
  project   = var.project_id
  secret_id = "feedback-ip-hash-salt"
  labels    = var.labels

  replication {
    auto {}
  }
}

resource "google_secret_manager_secret_version" "ip_hash_salt" {
  secret      = google_secret_manager_secret.ip_hash_salt.id
  secret_data = random_password.ip_hash_salt.result
}

resource "google_secret_manager_secret_iam_member" "feedback_salt_accessor" {
  project   = var.project_id
  secret_id = google_secret_manager_secret.ip_hash_salt.secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.feedback_api.email}"
}

# Private GCS bucket for packaged function source code (no public access)
resource "google_storage_bucket" "source_bucket" {
  name                        = "${var.project_id}-feedback-api-src"
  project                     = var.project_id
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = true
  labels                      = var.labels
}

data "archive_file" "source_zip" {
  type        = "zip"
  source_dir  = var.source_dir
  output_path = "${path.module}/feedback_api.zip"
  excludes    = ["__pycache__", "*.pyc"]
}

resource "google_storage_bucket_object" "source_object" {
  name   = "feedback-api-${data.archive_file.source_zip.output_md5}.zip"
  bucket = google_storage_bucket.source_bucket.name
  source = data.archive_file.source_zip.output_path
}

# 2nd gen Cloud Run function (Python 3.12, HTTPS trigger)
resource "google_cloudfunctions2_function" "feedback_api" {
  name        = "feedback-api"
  project     = var.project_id
  location    = var.region
  description = "CloudOps Portfolio Lab Feedback API (2nd gen Python 3.12)"
  labels      = var.labels

  build_config {
    runtime     = "python312"
    entry_point = "feedback_http"
    source {
      storage_source {
        bucket = google_storage_bucket.source_bucket.name
        object = google_storage_bucket_object.source_object.name
      }
    }
  }

  service_config {
    min_instance_count             = 0
    max_instance_count             = 3
    available_memory               = "256Mi"
    available_cpu                  = "1"
    timeout_seconds                = 30
    ingress_settings               = "ALLOW_ALL"
    all_traffic_on_latest_revision = true
    service_account_email          = google_service_account.feedback_api.email

    environment_variables = {
      ALLOWED_ORIGINS           = var.allowed_origins
      FIRESTORE_DATABASE_ID     = var.firestore_db_name
      RATE_LIMIT_MAX_REQUESTS   = "5"
      RATE_LIMIT_WINDOW_SECONDS = "60"
      LOG_LEVEL                 = "INFO"
    }

    secret_environment_variables {
      key        = "IP_HASH_SALT"
      project_id = var.project_id
      secret     = google_secret_manager_secret.ip_hash_salt.secret_id
      version    = "latest"
    }
  }

  depends_on = [
    google_project_iam_member.feedback_firestore_user,
    google_secret_manager_secret_iam_member.feedback_salt_accessor,
  ]
}

# Intentionally public HTTPS endpoint (explicitly allowlisted in scripts/audit.py)
resource "google_cloud_run_service_iam_member" "public_invoker" {
  project  = var.project_id
  location = var.region
  service  = google_cloudfunctions2_function.feedback_api.name
  role     = "roles/run.invoker"
  member   = "allUsers"
}

