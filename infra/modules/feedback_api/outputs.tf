output "function_name" {
  description = "Cloud Run function name."
  value       = google_cloudfunctions2_function.feedback_api.name
}

output "function_uri" {
  description = "Public HTTPS URI of the Feedback API."
  value       = google_cloudfunctions2_function.feedback_api.service_config[0].uri
}

output "service_account_email" {
  description = "Least-privilege runtime service account email."
  value       = google_service_account.feedback_api.email
}

