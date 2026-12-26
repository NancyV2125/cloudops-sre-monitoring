# Artifact Registry repository with automated cleanup policy
resource "google_artifact_registry_repository" "dashboard" {
  project       = var.project_id
  location      = var.region
  repository_id = "cloudops-dashboard"
  description   = "Docker images for CloudOps Portfolio Lab Ops Dashboard"
  format        = "DOCKER"
  labels        = var.labels

  cleanup_policies {
    id     = "keep-recent-5"
    action = "KEEP"
    most_recent_versions {
      keep_count = 5
    }
  }

  cleanup_policies {
    id     = "delete-older-30d"
    action = "DELETE"
    condition {
      tag_state  = "ANY"
      older_than = "2592000s" # 30 days
    }
  }
}

# Dedicated least-privilege service account for the Cloud Run dashboard
resource "google_service_account" "dashboard" {
  account_id   = "sa-dashboard"
  display_name = "CloudOps Dashboard Runtime SA"
  project      = var.project_id
}

# Read-only Firestore access scoped to the primary database via IAM condition
resource "google_project_iam_member" "dashboard_firestore_viewer" {
  project = var.project_id
  role    = "roles/datastore.viewer"
  member  = "serviceAccount:${google_service_account.dashboard.email}"

  condition {
    title       = "ReadOnlyPrimaryFirestoreDatabase"
    description = "Allow dashboard read-only aggregate counts from the primary database only."
    expression  = "resource.name.startsWith(\"projects/${var.project_id}/databases/${var.firestore_db_name}\")"
  }
}

resource "google_project_iam_member" "dashboard_log_writer" {
  project = var.project_id
  role    = "roles/logging.logWriter"
  member  = "serviceAccount:${google_service_account.dashboard.email}"
}

# Cloud Run v2 Service (min instances = 0, port 8080 only, health probes)
resource "google_cloud_run_v2_service" "dashboard" {
  name     = "cloudops-dashboard"
  project  = var.project_id
  location = var.region
  ingress  = "INGRESS_TRAFFIC_ALL"
  labels   = var.labels

  template {
    service_account = google_service_account.dashboard.email

    scaling {
      min_instance_count = 0
      max_instance_count = 2
    }

    containers {
      image = var.image_uri

      ports {
        container_port = 8080
      }

      resources {
        limits = {
          cpu    = "1"
          memory = "256Mi"
        }
        cpu_idle = true
      }

      env {
        name  = "ENABLE_FIRESTORE"
        value = "true"
      }

      env {
        name  = "FIRESTORE_DATABASE_ID"
        value = var.firestore_db_name
      }

      startup_probe {
        http_get {
          path = "/health"
          port = 8080
        }
        initial_delay_seconds = 5
        period_seconds        = 10
        failure_threshold     = 3
      }

      liveness_probe {
        http_get {
          path = "/health"
          port = 8080
        }
        period_seconds    = 30
        failure_threshold = 3
      }
    }
  }

  lifecycle {
    ignore_changes = [
      template[0].containers[0].image,
      client,
      client_version,
    ]
  }
}

# Intentionally public HTTPS endpoint (explicitly allowlisted in scripts/audit.py)
resource "google_cloud_run_v2_service_iam_member" "public_invoker" {
  project  = var.project_id
  location = var.region
  name     = google_cloud_run_v2_service.dashboard.name
  role     = "roles/run.invoker"
  member   = "allUsers"
}

