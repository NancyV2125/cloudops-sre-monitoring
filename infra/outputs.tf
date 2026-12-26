output "firebase_hosting_url" {
  description = "Primary HTTPS URL served by Firebase Hosting CDN."
  value       = module.static_site.default_url
}

output "feedback_api_url" {
  description = "HTTPS endpoint URL for the 2nd gen Feedback API Cloud Run function."
  value       = module.feedback_api.function_uri
}

output "dashboard_url" {
  description = "HTTPS URL for the Cloud Run Ops Dashboard service."
  value       = module.container_service.service_uri
}

output "artifact_registry_repo" {
  description = "Artifact Registry Docker repository URL."
  value       = module.container_service.repository_url
}

output "primary_firestore_database" {
  description = "Primary Firestore database name."
  value       = module.database.primary_database_name
}

output "isolation_test_firestore_database" {
  description = "Secondary Firestore database name used for S1 IAM isolation test (if enabled)."
  value       = module.database.isolation_test_database_name
}

output "feedback_api_service_account" {
  description = "Least-privilege service account email for the Feedback API."
  value       = module.feedback_api.service_account_email
}

output "dashboard_service_account" {
  description = "Least-privilege service account email for the Ops Dashboard."
  value       = module.container_service.service_account_email
}

output "monitoring_dashboard_id" {
  description = "Cloud Monitoring Golden Signals dashboard ID."
  value       = module.observability.dashboard_id
}

