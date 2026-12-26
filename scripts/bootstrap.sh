#!/usr/bin/env bash
# One-time bootstrap script for CloudOps Portfolio Lab (GCP).
# Creates:
#   1. Versioned GCS bucket for Terraform remote state (private, uniform access)
#   2. Dedicated CI/CD deployer service account (least-privilege, no keys!)
#   3. GitHub OIDC Workload Identity Pool & Provider
#
# Usage:
#   export PROJECT_ID="your-gcp-project-id"
#   export REGION="asia-south1"
#   export GITHUB_REPO="your-username/cloudops-portfolio-lab"
#   bash scripts/bootstrap.sh

set -euo pipefail

: "${PROJECT_ID:?Set PROJECT_ID}"
: "${REGION:=asia-south1}"
: "${GITHUB_REPO:?Set GITHUB_REPO (format: owner/repo)}"

STATE_BUCKET="${PROJECT_ID}-tf-state"
POOL_ID="github-actions-pool"
PROVIDER_ID="github-oidc-provider"
DEPLOYER_SA="sa-github-deployer"
DEPLOYER_EMAIL="${DEPLOYER_SA}@${PROJECT_ID}.iam.gserviceaccount.com"

echo "==> Setting project to ${PROJECT_ID}"
gcloud config set project "${PROJECT_ID}"

echo "==> Enabling bootstrap APIs"
gcloud services enable \
  iamcredentials.googleapis.com \
  sts.googleapis.com \
  iam.googleapis.com \
  storage.googleapis.com \
  cloudresourcemanager.googleapis.com

echo "==> Creating versioned Terraform state bucket: gs://${STATE_BUCKET}"
if ! gcloud storage buckets describe "gs://${STATE_BUCKET}" >/dev/null 2>&1; then
  gcloud storage buckets create "gs://${STATE_BUCKET}" \
    --location="${REGION}" \
    --uniform-bucket-level-access \
    --public-access-prevention
fi
gcloud storage buckets update "gs://${STATE_BUCKET}" --versioning

echo "==> Creating CI/CD deployer service account: ${DEPLOYER_EMAIL}"
if ! gcloud iam service-accounts describe "${DEPLOYER_EMAIL}" >/dev/null 2>&1; then
  gcloud iam service-accounts create "${DEPLOYER_SA}" \
    --display-name="GitHub Actions OIDC Deployer"
fi

echo "==> Granting least-privilege deployment roles (NO Owner/Editor)"
for ROLE in \
  roles/artifactregistry.writer \
  roles/cloudfunctions.developer \
  roles/run.admin \
  roles/datastore.owner \
  roles/firebasehosting.admin \
  roles/iam.serviceAccountAdmin \
  roles/iam.serviceAccountUser \
  roles/logging.configWriter \
  roles/monitoring.admin \
  roles/secretmanager.admin \
  roles/serviceusage.serviceUsageAdmin \
  roles/storage.admin; do
  gcloud projects add-iam-policy-binding "${PROJECT_ID}" \
    --member="serviceAccount:${DEPLOYER_EMAIL}" \
    --role="${ROLE}" \
    --quiet >/dev/null
done

echo "==> Creating Workload Identity Pool: ${POOL_ID}"
if ! gcloud iam workload-identity-pools describe "${POOL_ID}" --location="global" >/dev/null 2>&1; then
  gcloud iam workload-identity-pools create "${POOL_ID}" \
    --location="global" \
    --display-name="GitHub Actions Pool"
fi

PROJECT_NUMBER="$(gcloud projects describe "${PROJECT_ID}" --format='value(projectNumber)')"
POOL_NAME="projects/${PROJECT_NUMBER}/locations/global/workloadIdentityPools/${POOL_ID}"

echo "==> Creating GitHub OIDC Provider: ${PROVIDER_ID}"
if ! gcloud iam workload-identity-pools providers describe "${PROVIDER_ID}" \
  --location="global" --workload-identity-pool="${POOL_ID}" >/dev/null 2>&1; then
  gcloud iam workload-identity-pools providers create-oidc "${PROVIDER_ID}" \
    --location="global" \
    --workload-identity-pool="${POOL_ID}" \
    --display-name="GitHub OIDC" \
    --issuer-uri="https://token.actions.githubusercontent.com" \
    --attribute-mapping="google.subject=assertion.sub,attribute.repository=assertion.repository,attribute.ref=assertion.ref" \
    --attribute-condition="assertion.repository=='${GITHUB_REPO}'"
fi

echo "==> Binding GitHub repo ${GITHUB_REPO} to ${DEPLOYER_EMAIL}"
gcloud iam service-accounts add-iam-policy-binding "${DEPLOYER_EMAIL}" \
  --role="roles/iam.workloadIdentityUser" \
  --member="principalSet://iam.googleapis.com/${POOL_NAME}/attribute.repository/${GITHUB_REPO}" \
  --quiet >/dev/null

WIF_PROVIDER="${POOL_NAME}/providers/${PROVIDER_ID}"

cat <<EOF

Bootstrap complete! Save these values as GitHub Actions repository variables/secrets:
  GCP_PROJECT_ID       = ${PROJECT_ID}
  GCP_REGION           = ${REGION}
  TF_STATE_BUCKET      = ${STATE_BUCKET}
  GCP_WIF_PROVIDER     = ${WIF_PROVIDER}
  GCP_SERVICE_ACCOUNT  = ${DEPLOYER_EMAIL}

EOF

