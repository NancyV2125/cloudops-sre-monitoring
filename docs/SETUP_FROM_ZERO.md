# Setup From Zero (Exact Click-by-Click & Copy-Paste Guide)

This guide covers every one-time step that requires your personal accounts, logins, billing setup, or secret entry.

---

## 1. Install Required Local Tools (Windows)
Run these commands in an elevated or normal PowerShell window if you don't have them installed yet:

```powershell
winget install --id Git.Git -e
winget install --id Google.CloudSDK -e
winget install --id Hashicorp.Terraform -e
winget install --id OpenJS.NodeJS.LTS -e
winget install --id Docker.DockerDesktop -e
```

After installing Node.js, install Firebase CLI and Newman:
```powershell
npm install -g firebase-tools newman
```

---

## 2. Create a GCP Project & Enable Billing
1. Go to [Google Cloud Console](https://console.cloud.google.com/).
2. Click **Select a project → New Project**. Name it e.g. `cloudops-portfolio-nancy`.
3. Note your exact **Project ID** and **Billing Account ID** (Billing → Overview).
4. **Firebase Console:** Go to [Firebase Console](https://console.firebase.google.com/) → **Add project** → select your existing GCP project → keep Blaze (pay-as-you-go) plan linked so Cloud Run functions & Firestore TTL (optional) can work.
5. Set a **USD 1 budget alert** immediately (the Terraform `observability` module also creates one if you supply `billing_account_id`).

---

## 3. Run the One-Time Bootstrap Script
```powershell
gcloud auth login
gcloud auth application-default login

.\scripts\bootstrap.ps1 `
  -ProjectId "YOUR_GCP_PROJECT_ID" `
  -GitHubRepo "YOUR_GITHUB_USERNAME/cloudops-portfolio-lab" `
  -Region "asia-south1"
```

Copy the 5 values printed at the end (`GCP_PROJECT_ID`, `GCP_REGION`, `TF_STATE_BUCKET`, `GCP_WIF_PROVIDER`, `GCP_SERVICE_ACCOUNT`).

---

## 4. Configure GitHub Repository Variables & Secrets
In your GitHub repository → **Settings → Secrets and variables → Actions**:

**Variables (non-secret):**
- `GCP_PROJECT_ID`
- `GCP_REGION` (`asia-south1`)
- `TF_STATE_BUCKET`
- `GCP_WIF_PROVIDER`
- `GCP_SERVICE_ACCOUNT`
- `ALERT_EMAIL` (your email for monitoring & budget alerts)
- `AZURE_SWA_HOSTNAME` (fill after step 6)

**Secrets:**
- `AZURE_STATIC_WEB_APPS_API_TOKEN` (from step 6)

---

## 5. First Terraform Apply & Updating Frontend Config
```powershell
cd infra
Copy-Item terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars with your project_id, alert_email, dashboard_image, etc.

terraform init `
  -backend-config="bucket=YOUR_GCP_PROJECT_ID-tf-state" `
  -backend-config="prefix=cloudops-portfolio/prod"

terraform plan
terraform apply
```

Note the outputs: `firebase_hosting_url`, `feedback_api_url`, `dashboard_url`.
Update `frontend/js/config.js` with your real `feedback_api_url` and `dashboard_url`, then commit and push to `main`.

---

## 6. Create Azure Static Web Apps Replica (Free Tier)
1. Go to [Azure Portal](https://portal.azure.com/) → **Create a resource → Static Web App**.
2. Plan type: **Free**.
3. Deployment details: **Other** (or connect GitHub directly).
4. Copy the generated hostname into `AZURE_SWA_HOSTNAME` and click **Manage deployment token** → copy it into GitHub Secret `AZURE_STATIC_WEB_APPS_API_TOKEN`.
5. Push a change to `frontend/` on `main` (or manually trigger the `Azure Static Web Apps` workflow).

---

## 7. Safe Destroy & Recreate Procedure
> **Important:** The Terraform GCS state bucket (`YOUR_PROJECT_ID-tf-state`) is created by `bootstrap.ps1` **outside** Terraform state, so `terraform destroy` will NOT delete your remote state or version history.

Before destroying:
1. Export any Firestore feedback records you want to keep.
2. Run:
```powershell
cd infra
terraform destroy
```
3. To recreate the environment cleanly:
```powershell
terraform apply
```
4. Verify drift-free state with a second plan:
```powershell
terraform plan   # Expected: "No changes. Your infrastructure matches the configuration."
```

