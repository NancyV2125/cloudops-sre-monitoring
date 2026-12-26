# Primary Firestore database (Native mode).
# Note: Only the (default) database receives the Always Free daily quota.
resource "google_firestore_database" "primary" {
  project                     = var.project_id
  name                        = "(default)"
  location_id                 = var.location_id
  type                        = "FIRESTORE_NATIVE"
  concurrency_mode            = "OPTIMISTIC"
  app_engine_integration_mode = "DISABLED"
  delete_protection_state     = "DELETE_PROTECTION_DISABLED"
}

# Managed TTL policy for feedback documents (180 days ahead in document `ttl` field).
# Official docs note managed TTL deletes do NOT include free usage and require billing enabled.
resource "google_firestore_field" "feedback_ttl" {
  count      = var.enable_ttl_policy ? 1 : 0
  project    = var.project_id
  database   = google_firestore_database.primary.name
  collection = "feedback"
  field      = "ttl"

  ttl_config {}
}

resource "google_firestore_field" "rate_limits_ttl" {
  count      = var.enable_ttl_policy ? 1 : 0
  project    = var.project_id
  database   = google_firestore_database.primary.name
  collection = "rate_limits"
  field      = "ttl"

  ttl_config {}
}

# Secondary database used solely for honest S1 IAM isolation testing.
# Firestore IAM permissions apply at DATABASE level, not per collection.
resource "google_firestore_database" "isolation_test" {
  count                       = var.create_isolation_test_db ? 1 : 0
  project                     = var.project_id
  name                        = "portfolio-isolation-test"
  location_id                 = var.location_id
  type                        = "FIRESTORE_NATIVE"
  concurrency_mode            = "OPTIMISTIC"
  app_engine_integration_mode = "DISABLED"
  delete_protection_state     = "DELETE_PROTECTION_DISABLED"
}

