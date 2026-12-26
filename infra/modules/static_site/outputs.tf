output "site_id" {
  description = "Firebase Hosting site ID."
  value       = google_firebase_hosting_site.portfolio.site_id
}

output "default_url" {
  description = "Default HTTPS CDN URL for the portfolio site."
  value       = google_firebase_hosting_site.portfolio.default_url
}

