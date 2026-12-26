output "dashboard_id" {
  description = "Cloud Monitoring Golden Signals dashboard ID."
  value       = google_monitoring_dashboard.golden_signals.id
}

output "notification_channel_id" {
  description = "Email notification channel ID."
  value       = google_monitoring_notification_channel.email.id
}

