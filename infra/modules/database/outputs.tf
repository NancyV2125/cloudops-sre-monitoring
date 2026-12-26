output "primary_database_name" {
  description = "Primary Firestore database name."
  value       = google_firestore_database.primary.name
}

output "isolation_test_database_name" {
  description = "Secondary Firestore database name for S1 test (empty string if disabled)."
  value       = var.create_isolation_test_db ? google_firestore_database.isolation_test[0].name : ""
}

