locals {
  common_labels = {
    project     = "cloudops-portfolio-lab"
    environment = var.environment
    managed_by  = "terraform"
  }

  required_apis = [
    "artifactregistry.googleapis.com",
    "cloudbuild.googleapis.com",
    "cloudfunctions.googleapis.com",
    "cloudresourcemanager.googleapis.com",
    "eventarc.googleapis.com",
    "firebase.googleapis.com",
    "firebasehosting.googleapis.com",
    "firestore.googleapis.com",
    "iam.googleapis.com",
    "logging.googleapis.com",
    "monitoring.googleapis.com",
    "run.googleapis.com",
    "secretmanager.googleapis.com",
  ]
}

resource "google_project_service" "apis" {
  for_each           = toset(local.required_apis)
  project            = var.project_id
  service            = each.value
  disable_on_destroy = false
}

module "static_site" {
  source     = "./modules/static_site"
  project_id = var.project_id
  site_id    = "${var.project_id}-portfolio"

  depends_on = [google_project_service.apis]
}

module "database" {
  source                   = "./modules/database"
  project_id               = var.project_id
  location_id              = var.firestore_location
  enable_ttl_policy        = var.enable_ttl_policy
  create_isolation_test_db = var.create_isolation_test_db

  depends_on = [google_project_service.apis]
}

module "feedback_api" {
  source            = "./modules/feedback_api"
  project_id        = var.project_id
  region            = var.region
  environment       = var.environment
  allowed_origins   = var.allowed_origins
  source_dir        = "${path.module}/../functions/feedback_api"
  firestore_db_name = module.database.primary_database_name
  labels            = local.common_labels

  depends_on = [module.database, google_project_service.apis]
}

module "container_service" {
  source            = "./modules/container_service"
  project_id        = var.project_id
  region            = var.region
  environment       = var.environment
  image_uri         = var.dashboard_image
  firestore_db_name = module.database.primary_database_name
  labels            = local.common_labels

  depends_on = [module.database, google_project_service.apis]
}

module "observability" {
  source             = "./modules/observability"
  project_id         = var.project_id
  region             = var.region
  alert_email        = var.alert_email
  function_name      = module.feedback_api.function_name
  run_service_name   = module.container_service.service_name
  website_hostname   = var.website_hostname
  dashboard_hostname = trimprefix(module.container_service.service_uri, "https://")
  billing_account_id = var.billing_account_id

  depends_on = [module.feedback_api, module.container_service, google_project_service.apis]
}

