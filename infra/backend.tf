terraform {
  # Remote state stored in a versioned Google Cloud Storage (GCS) bucket.
  # GCS natively provides atomic state locking via .tflock objects using
  # precondition headers (x-goog-if-generation-match: 0). No extra lock table needed.
  # Pass bucket/prefix at init time:
  #   terraform init -backend-config="bucket=YOUR_STATE_BUCKET" -backend-config="prefix=cloudops-portfolio/prod"
  backend "gcs" {}
}

