# Multi-Cloud Comparison: Firebase Hosting vs Azure Static Web Apps (M8)

As part of Module M8, the exact same static portfolio (`frontend/`) is configured for deployment to both **Google Firebase Hosting** (primary) and **Microsoft Azure Static Web Apps** (multi-cloud replica) from this single GitHub repository.

| Dimension | Firebase Hosting (GCP) | Azure Static Web Apps (Microsoft) |
|---|---|---|
| **Global CDN & HTTPS** | Global edge CDN with automatic free TLS certificates | Global distributed edge with automatic free TLS certificates |
| **Free Tier Bandwidth & Storage** | 10 GB storage, 360 MB/day (~10 GB/month) transfer (Spark/Blaze) | 100 GB bandwidth/month, 250 MB per app |
| **Custom Headers & Caching** | Configured in `firebase.json` (`headers` array) | Configured in `frontend/staticwebapp.config.json` (`globalHeaders` + `routes`) |
| **Preview Deployments** | Built-in preview channels (`FirebaseExtended/action-hosting-deploy@v0`) | Automatic PR staging environments closed when PR closes |
| **CI/CD Authentication** | Keyless GitHub OIDC via Google Workload Identity Federation | Deployment token (`AZURE_STATIC_WEB_APPS_API_TOKEN`) in GitHub Secrets |
| **Native Backend Integration** | Tightly integrated with Cloud Run functions & Firestore | Tightly integrated with Azure Functions & Cosmos DB |
| **Terraform Management** | `google_firebase_hosting_site` in `infra/modules/static_site` | `azurerm_static_web_app` (optional extension) |
| **Best Fit in This Lab** | Primary host sharing project IAM, monitoring, and budget with API/DB | Independent cloud fault-domain replica demonstrating portability |

## Key Engineering Takeaway
Keeping the front-end pure HTML5/CSS3/JS with zero vendor-specific build runtime allowed deploying the identical `frontend/` directory to two competing cloud CDNs using only two small configuration files (`firebase.json` and `frontend/staticwebapp.config.json`).

