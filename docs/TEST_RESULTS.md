# Test Results — CloudOps Portfolio Lab

**Honesty Policy:** Only checks actually executed on this workstation (`Python 3.12.10`, Windows) are marked **PASS**. Tests requiring cloud accounts, billing, Docker, Terraform, or Newman CLI are explicitly marked **Pending**.

## Summary of Executed Checks
| Check | Command | Result | Date |
|---|---|---|---|
| Python Linting (`flake8`) | `python -m flake8 app/ functions/ scripts/audit.py tests/ --max-line-length=120` | **PASS** (exit code 0, 0 issues) | 2026-12-26 |
| Unit Test Suite (`pytest`) | `python -m pytest tests/ -v` | **PASS** (18 passed in 1.70s) | 2026-12-26 |

---

## Front-End Tests (`F1–F6`)
| ID | Description | Status | Evidence / Notes |
|---|---|---|---|
| F1 | Live HTTPS load from CDN URL | **Pending** | Deploy to Firebase Hosting (`docs/SETUP_FROM_ZERO.md`). |
| F2 | Direct storage access impossible | **Pending** | Verify `public_access_prevention = "enforced"` & `firestore.rules` after apply. |
| F3 | Empty form client validation | **Pending** | Code implemented in `frontend/js/app.js`; verify in browser. |
| F4 | Bad email client validation | **Pending** | `EMAIL_REGEX` implemented in `frontend/js/app.js`; verify in browser. |
| F5 | 375 px mobile layout (no horizontal scroll) | **Pending** | Responsive breakpoints & `overflow-x: hidden` in `frontend/css/styles.css`. |
| F6 | New content visible after redeploy | **Pending** | HTML uses `Cache-Control: public, max-age=0, must-revalidate` in `firebase.json`. |

---

## API Tests (`A1–A8` + Rate Limit `429`) — Mocked Unit Tests
| ID | Test Case | Status | Evidence |
|---|---|---|---|
| A1 | Valid submission → 201 + UUID v4 + UTC timestamp + salted IP hash + TTL | **PASS** | `tests/test_feedback_api.py::test_a1_valid_submission_returns_201_and_stores_schema` |
| A2 | Missing required field → 400 | **PASS** | `tests/test_feedback_api.py::test_a2_missing_field_returns_400` |
| A3 | Invalid email format → 400 | **PASS** | `tests/test_feedback_api.py::test_a3_invalid_email_returns_400` |
| A4 | 1500-character message → 400 | **PASS** | `tests/test_feedback_api.py::test_a4_oversized_message_1500_chars_returns_400` |
| A5 | Malformed JSON body → 400 | **PASS** | `tests/test_feedback_api.py::test_a5_malformed_json_returns_400` |
| A6 | Script/HTML injection sanitised | **PASS** | `tests/test_feedback_api.py::test_a6_script_injection_is_sanitised` |
| A7 | CORS preflight (`OPTIONS`) allow/deny | **PASS** | `tests/test_feedback_api.py::test_a7_cors_preflight_allowed_and_disallowed` |
| A8 | Database failure → 500 + structured ERROR log | **PASS** | `tests/test_feedback_api.py::test_a8_database_failure_returns_500_and_logs` |
| RL-429 | Rate limit exceeded → 429 + `Retry-After` | **PASS** | `tests/test_feedback_api.py::test_rate_limit_returns_429_with_retry_after` |
| BND | Name bounds validation (< 2 chars rejected) | **PASS** | `tests/test_feedback_api.py::test_validator_name_bounds` |

Live Newman CLI run against deployed API: **Pending** (`tests/postman/cloudops_collection.json`).

---

## Container & Pipeline Tests (`C1–C3`, `D1–D4`)
| ID | Description | Status | Evidence / Notes |
|---|---|---|---|
| C1 | Local Docker build & run (< 200 MB) | **Pending** | `docker` CLI not installed on this machine; Dockerfile ready in `app/Dockerfile`. |
| C2 | `GET /health` returns `{"status":"UP"}` | **PASS** | `tests/test_dashboard_app.py::test_health_endpoint_returns_up` |
| C3 | `GET /stats` aggregate-only (zero PII) & `/` dashboard renders | **PASS** | `test_stats_endpoint_returns_aggregate_counts_only`, `test_dashboard_html_renders_cards_table_and_chart` |
| D1 | Failing test blocks deployment | **Pending** | `needs: ci_checks` gate configured in `.github/workflows/ci-cd.yml`. |
| D2 | Passing commit on `main` deploys SHA-tagged image | **Pending** | Requires GitHub repo + GCP WIF bootstrap. |
| D3 | Broken image kept at zero traffic / rolled back | **Pending** | Canary `--no-traffic` + `/health` probe configured in `.github/workflows/ci-cd.yml`. |
| D4 | No credentials in repo or logs | **Pending** | Gitleaks step configured; no SA keys or `.env` files committed. |

---

## IaC, Monitoring & Security Tests (`I1–I3`, `M1–M3`, `S1–S3`)
| ID | Description | Status | Evidence / Notes |
|---|---|---|---|
| I1 | `terraform validate` | **Pending** | `terraform` CLI not installed locally; configured in CI. |
| I2 | Second `terraform plan` shows no changes | **Pending** | Run after first `terraform apply`. |
| I3 | `terraform destroy` then `apply` recreates env | **Pending** | Safe procedure documented in `docs/SETUP_FROM_ZERO.md`. |
| M1 | Structured JSON log delivery | **Pending** | Logging format verified locally; live Cloud Logging check pending deploy. |
| M2 | 3 forced API errors send alert email | **Pending** | Alert policy configured in `infra/modules/observability/main.tf`. |
| M3 | Golden Signals dashboard complete | **Pending** | Dashboard JSON defined in `infra/modules/observability/main.tf`. |
| S1 | Cross-database IAM denial (second DB `portfolio-isolation-test`) | **Pending** | IAM condition scopes access at database level (ADR-004). |
| S2 | No public GCS buckets (audit script logic) | **PASS (unit)** / **Pending (live)** | `tests/test_audit.py` (5/5 passed). Live run pending GCP login. |
| S3 | Only port 8080 exposed / firewall audit logic | **PASS (unit)** / **Pending (live)** | `EXPOSE 8080` in `app/Dockerfile`; `test_flags_open_firewall_rule` passed. |

---

## Performance & Deployment Timing
| Metric | Target | Result |
|---|---|---|
| Cached page TTFB | < 100 ms | **Pending** (`python scripts/perf_test.py`) |
| Warm API response | < 200 ms | **Pending** |
| Cold start | < 1000 ms | **Pending** |
| CI/CD pipeline duration | < 8 min | **Pending** |
| Manual deployment time (user-timed) | Baseline | **Pending** (please time manually during first deploy) |

