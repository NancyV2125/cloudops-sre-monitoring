output "repository_url" {
  description = "Artifact Registry Docker repository URL."
  value       = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.dashboard.repository_id}"
}

output "service_name" {
  description = "Cloud Run service name."
  value       = google_cloud_run_v2_service.dashboard.name
}

output "service_uri" {
  description = "Public HTTPS URI of the Cloud Run Ops Dashboard."
  value       = google_cloud_run_v2_service.dashboard.uri
}

output "service_account_email" {
  description = "Least-privilege runtime service account email."
  value       = google_service_account.dashboard.email
}

