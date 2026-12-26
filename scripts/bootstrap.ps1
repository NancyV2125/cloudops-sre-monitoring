<#
One-time bootstrap script (Windows PowerShell) for CloudOps Portfolio Lab.
Requires: gcloud CLI authenticated (`gcloud auth login`).
#>
param(
  [Parameter(Mandatory = $true)][string]$ProjectId,
  [Parameter(Mandatory = $true)][string]$GitHubRepo,
  [string]$Region = "asia-south1"
)

$ErrorActionPreference = "Stop"
$StateBucket = "$ProjectId-tf-state"
$PoolId = "github-actions-pool"
$ProviderId = "github-oidc-provider"
$DeployerSa = "sa-github-deployer"
$DeployerEmail = "$DeployerSa@$ProjectId.iam.gserviceaccount.com"

Write-Host "==> Setting project to $ProjectId"
gcloud config set project $ProjectId

Write-Host "==> Enabling bootstrap APIs"
gcloud services enable iamcredentials.googleapis.com sts.googleapis.com iam.googleapis.com storage.googleapis.com cloudresourcemanager.googleapis.com

Write-Host "==> Creating versioned Terraform state bucket: gs://$StateBucket"
gcloud storage buckets create "gs://$StateBucket" --location=$Region --uniform-bucket-level-access --public-access-prevention 2>$null
gcloud storage buckets update "gs://$StateBucket" --versioning

Write-Host "==> Creating CI/CD deployer service account: $DeployerEmail"
gcloud iam service-accounts create $DeployerSa --display-name="GitHub Actions OIDC Deployer" 2>$null

$Roles = @(
  "roles/artifactregistry.writer",
  "roles/cloudfunctions.developer",
  "roles/run.admin",
  "roles/datastore.owner",
  "roles/firebasehosting.admin",
  "roles/iam.serviceAccountAdmin",
  "roles/iam.serviceAccountUser",
  "roles/logging.configWriter",
  "roles/monitoring.admin",
  "roles/secretmanager.admin",
  "roles/serviceusage.serviceUsageAdmin",
  "roles/storage.admin"
)
foreach ($Role in $Roles) {
  gcloud projects add-iam-policy-binding $ProjectId --member="serviceAccount:$DeployerEmail" --role=$Role --quiet | Out-Null
}

Write-Host "==> Creating Workload Identity Pool & GitHub OIDC Provider"
gcloud iam workload-identity-pools create $PoolId --location="global" --display-name="GitHub Actions Pool" 2>$null
$ProjectNumber = gcloud projects describe $ProjectId --format="value(projectNumber)"
$PoolName = "projects/$ProjectNumber/locations/global/workloadIdentityPools/$PoolId"

gcloud iam workload-identity-pools providers create-oidc $ProviderId `
  --location="global" `
  --workload-identity-pool=$PoolId `
  --display-name="GitHub OIDC" `
  --issuer-uri="https://token.actions.githubusercontent.com" `
  --attribute-mapping="google.subject=assertion.sub,attribute.repository=assertion.repository,attribute.ref=assertion.ref" `
  --attribute-condition="assertion.repository=='$GitHubRepo'" 2>$null

gcloud iam service-accounts add-iam-policy-binding $DeployerEmail `
  --role="roles/iam.workloadIdentityUser" `
  --member="principalSet://iam.googleapis.com/$PoolName/attribute.repository/$GitHubRepo" `
  --quiet | Out-Null

Write-Host "`nBootstrap complete! Add these GitHub Actions repository variables:"
Write-Host "  GCP_PROJECT_ID      = $ProjectId"
Write-Host "  GCP_REGION          = $Region"
Write-Host "  TF_STATE_BUCKET     = $StateBucket"
Write-Host "  GCP_WIF_PROVIDER    = $PoolName/providers/$ProviderId"
Write-Host "  GCP_SERVICE_ACCOUNT = $DeployerEmail"

