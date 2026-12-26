# Retain default Cloud Logging bucket for 30 days (cost-effective free-tier friendly)
resource "google_logging_project_bucket_config" "default" {
  project        = var.project_id
  location       = "global"
  bucket_id      = "_Default"
  retention_days = 30
}

# Email notification channel
resource "google_monitoring_notification_channel" "email" {
  project      = var.project_id
  display_name = "CloudOps Alerts Email"
  type         = "email"
  labels = {
    email_address = var.alert_email
  }
}

# Uptime Check: Static Portfolio Website (HTTPS)
resource "google_monitoring_uptime_check_config" "website" {
  project      = var.project_id
  display_name = "Portfolio Website Uptime"
  timeout      = "10s"
  period       = "300s"

  http_check {
    path         = "/"
    port         = 443
    use_ssl      = true
    validate_ssl = true
  }

  monitored_resource {
    type = "uptime_url"
    labels = {
      project_id = var.project_id
      host       = var.website_hostname
    }
  }
}

# Uptime Check: Container Dashboard /health
resource "google_monitoring_uptime_check_config" "dashboard_health" {
  project      = var.project_id
  display_name = "Dashboard /health Uptime"
  timeout      = "10s"
  period       = "300s"

  http_check {
    path         = "/health"
    port         = 443
    use_ssl      = true
    validate_ssl = true
  }

  monitored_resource {
    type = "uptime_url"
    labels = {
      project_id = var.project_id
      host       = var.dashboard_hostname
    }
  }
}

# Alert 1: Function >= 3 errors (4xx/5xx or execution errors) in 5 minutes
resource "google_monitoring_alert_policy" "function_errors" {
  project      = var.project_id
  display_name = "Feedback API: >= 3 errors in 5m"
  combiner     = "OR"
  notification_channels = [google_monitoring_notification_channel.email.id]

  conditions {
    display_name = "Cloud Run function error count >= 3 in 5m"
    condition_threshold {
      filter          = "resource.type=\"cloud_run_revision\" AND resource.labels.service_name=\"${var.function_name}\" AND metric.type=\"run.googleapis.com/request_count\" AND metric.labels.response_code_class!=\"2xx\""
      duration        = "0s"
      comparison      = "COMPARISON_GT"
      threshold_value = 2
      aggregations {
        alignment_period   = "300s"
        per_series_aligner = "ALIGN_SUM"
      }
    }
  }
}

# Alert 2: Function p95 duration > 1000 ms
resource "google_monitoring_alert_policy" "function_latency_p95" {
  project      = var.project_id
  display_name = "Feedback API: p95 latency > 1000ms"
  combiner     = "OR"
  notification_channels = [google_monitoring_notification_channel.email.id]

  conditions {
    display_name = "Request latency p95 > 1000ms"
    condition_threshold {
      filter          = "resource.type=\"cloud_run_revision\" AND resource.labels.service_name=\"${var.function_name}\" AND metric.type=\"run.googleapis.com/request_latencies\""
      duration        = "300s"
      comparison      = "COMPARISON_GT"
      threshold_value = 1000
      aggregations {
        alignment_period   = "300s"
        per_series_aligner = "ALIGN_PERCENTILE_95"
      }
    }
  }
}

# Alert 3: API any 5xx in 5 minutes
resource "google_monitoring_alert_policy" "api_5xx" {
  project      = var.project_id
  display_name = "Feedback API: Any 5xx in 5m"
  combiner     = "OR"
  notification_channels = [google_monitoring_notification_channel.email.id]

  conditions {
    display_name = "Any 5xx response in 5 minutes"
    condition_threshold {
      filter          = "resource.type=\"cloud_run_revision\" AND resource.labels.service_name=\"${var.function_name}\" AND metric.type=\"run.googleapis.com/request_count\" AND metric.labels.response_code_class=\"5xx\""
      duration        = "0s"
      comparison      = "COMPARISON_GT"
      threshold_value = 0
      aggregations {
        alignment_period   = "300s"
        per_series_aligner = "ALIGN_SUM"
      }
    }
  }
}

# Alert 4: Container CPU > 80% for 10 minutes
resource "google_monitoring_alert_policy" "container_cpu" {
  project      = var.project_id
  display_name = "Dashboard Container: CPU > 80% for 10m"
  combiner     = "OR"
  notification_channels = [google_monitoring_notification_channel.email.id]

  conditions {
    display_name = "CPU utilization > 80%"
    condition_threshold {
      filter          = "resource.type=\"cloud_run_revision\" AND resource.labels.service_name=\"${var.run_service_name}\" AND metric.type=\"run.googleapis.com/container/cpu/utilizations\""
      duration        = "600s"
      comparison      = "COMPARISON_GT"
      threshold_value = 0.8
      aggregations {
        alignment_period   = "60s"
        per_series_aligner = "ALIGN_PERCENTILE_95"
      }
    }
  }
}

# Alert 5: Container health check failing
resource "google_monitoring_alert_policy" "dashboard_health_fail" {
  project      = var.project_id
  display_name = "Dashboard Container: Health check failing"
  combiner     = "OR"
  notification_channels = [google_monitoring_notification_channel.email.id]

  conditions {
    display_name = "Dashboard uptime check failure"
    condition_threshold {
      filter          = "resource.type=\"uptime_url\" AND metric.type=\"monitoring.googleapis.com/uptime_check/check_passed\" AND metric.labels.check_id=\"${google_monitoring_uptime_check_config.dashboard_health.uptime_check_id}\""
      duration        = "300s"
      comparison      = "COMPARISON_LT"
      threshold_value = 1
      aggregations {
        alignment_period     = "300s"
        per_series_aligner   = "ALIGN_FRACTION_TRUE"
        cross_series_reducer = "REDUCE_MEAN"
      }
    }
  }
}

# Alert 6: Website uptime check failing
resource "google_monitoring_alert_policy" "website_uptime_fail" {
  project      = var.project_id
  display_name = "Portfolio Website: Uptime check failing"
  combiner     = "OR"
  notification_channels = [google_monitoring_notification_channel.email.id]

  conditions {
    display_name = "Website uptime check failure"
    condition_threshold {
      filter          = "resource.type=\"uptime_url\" AND metric.type=\"monitoring.googleapis.com/uptime_check/check_passed\" AND metric.labels.check_id=\"${google_monitoring_uptime_check_config.website.uptime_check_id}\""
      duration        = "300s"
      comparison      = "COMPARISON_LT"
      threshold_value = 1
      aggregations {
        alignment_period     = "300s"
        per_series_aligner   = "ALIGN_FRACTION_TRUE"
        cross_series_reducer = "REDUCE_MEAN"
      }
    }
  }
}

# Alert 7: Firestore reads nearing free daily quota (40,000 / 50,000 free/day)
resource "google_monitoring_alert_policy" "firestore_quota" {
  project      = var.project_id
  display_name = "Firestore: Document reads nearing free quota"
  combiner     = "OR"
  notification_channels = [google_monitoring_notification_channel.email.id]

  conditions {
    display_name = "Firestore reads > 40,000 per day"
    condition_threshold {
      filter          = "resource.type=\"firestore_database\" AND metric.type=\"firestore.googleapis.com/document/read_count\""
      duration        = "0s"
      comparison      = "COMPARISON_GT"
      threshold_value = 40000
      aggregations {
        alignment_period   = "86400s"
        per_series_aligner = "ALIGN_SUM"
      }
    }
  }
}

# Alert 8: Firestore denied / throttled requests
resource "google_monitoring_alert_policy" "firestore_errors" {
  project      = var.project_id
  display_name = "Firestore: Rejected or throttled requests"
  combiner     = "OR"
  notification_channels = [google_monitoring_notification_channel.email.id]

  conditions {
    display_name = "Firestore non-OK response codes > 0 in 5m"
    condition_threshold {
      filter          = "resource.type=\"firestore_database\" AND metric.type=\"firestore.googleapis.com/api/request_count\" AND metric.labels.response_code!=\"OK\""
      duration        = "0s"
      comparison      = "COMPARISON_GT"
      threshold_value = 0
      aggregations {
        alignment_period   = "300s"
        per_series_aligner = "ALIGN_SUM"
      }
    }
  }
}

# Golden Signals Dashboard (Latency, Traffic, Errors, Saturation)
resource "google_monitoring_dashboard" "golden_signals" {
  project = var.project_id
  dashboard_json = jsonencode({
    displayName = "CloudOps Portfolio Lab — Golden Signals"
    gridLayout = {
      columns = 2
      widgets = [
        {
          title = "Traffic: Request Count (API & Dashboard)"
          xyChart = {
            dataSets = [{
              timeSeriesQuery = {
                timeSeriesFilter = {
                  filter = "resource.type=\"cloud_run_revision\" AND metric.type=\"run.googleapis.com/request_count\""
                  aggregation = {
                    alignmentPeriod  = "60s"
                    perSeriesAligner = "ALIGN_RATE"
                  }
                }
              }
              plotType = "LINE"
            }]
          }
        },
        {
          title = "Errors: Non-2xx Responses"
          xyChart = {
            dataSets = [{
              timeSeriesQuery = {
                timeSeriesFilter = {
                  filter = "resource.type=\"cloud_run_revision\" AND metric.type=\"run.googleapis.com/request_count\" AND metric.labels.response_code_class!=\"2xx\""
                  aggregation = {
                    alignmentPeriod  = "60s"
                    perSeriesAligner = "ALIGN_SUM"
                  }
                }
              }
              plotType = "STACKED_BAR"
            }]
          }
        },
        {
          title = "Latency: Request Latency (p95 ms)"
          xyChart = {
            dataSets = [{
              timeSeriesQuery = {
                timeSeriesFilter = {
                  filter = "resource.type=\"cloud_run_revision\" AND metric.type=\"run.googleapis.com/request_latencies\""
                  aggregation = {
                    alignmentPeriod  = "60s"
                    perSeriesAligner = "ALIGN_PERCENTILE_95"
                  }
                }
              }
              plotType = "LINE"
            }]
          }
        },
        {
          title = "Saturation: Container CPU Utilization"
          xyChart = {
            dataSets = [{
              timeSeriesQuery = {
                timeSeriesFilter = {
                  filter = "resource.type=\"cloud_run_revision\" AND metric.type=\"run.googleapis.com/container/cpu/utilizations\""
                  aggregation = {
                    alignmentPeriod  = "60s"
                    perSeriesAligner = "ALIGN_PERCENTILE_95"
                  }
                }
              }
              plotType = "LINE"
            }]
          }
        }
      ]
    }
  })
}

# Billing Budget Alert (~USD 1) — created when billing_account_id is supplied
resource "google_billing_budget" "free_tier_guard" {
  count           = var.billing_account_id != "" ? 1 : 0
  billing_account = var.billing_account_id
  display_name    = "CloudOps Portfolio Lab USD 1 Guard"

  budget_filter {
    projects = ["projects/${var.project_id}"]
  }

  amount {
    specified_amount {
      currency_code = "USD"
      units         = "1"
    }
  }

  threshold_rules {
    threshold_percent = 0.5
  }
  threshold_rules {
    threshold_percent = 0.9
  }
  threshold_rules {
    threshold_percent = 1.0
  }

  all_updates_rule {
    monitoring_notification_channels = [google_monitoring_notification_channel.email.id]
  }
}

