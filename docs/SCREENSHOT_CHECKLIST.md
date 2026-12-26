# Screenshot Capture Checklist (For Final Report — Section 8)

Once your live GCP & Azure deployments are up, capture these screenshots and insert them into `docs/Final_Report.docx`:

- [ ] **S-01:** Live Firebase Hosting portfolio site (desktop 1280px, HTTPS padlock visible)
- [ ] **S-02:** Portfolio site at 375 px mobile viewport (Chrome DevTools, showing no horizontal scroll)
- [ ] **S-03:** Contact form inline validation errors (empty fields + bad email)
- [ ] **S-04:** Contact form submission success message showing returned `message_id`
- [ ] **S-05:** Firestore console showing stored document (`message_id`, `status: NEW`, `source_ip_hash`, `ttl`)
- [ ] **S-06:** Firestore `rules` tab showing deny-all direct client access
- [ ] **S-07:** Live Cloud Run Ops Dashboard (`/`) showing KPI cards, deployment table, and 7-day SVG chart
- [ ] **S-08:** Dashboard `/health` returning `{"status":"UP"}` and `/stats` showing aggregate counts only
- [ ] **S-09:** GitHub Actions CI/CD pipeline run (all checks green, canary smoke test passed)
- [ ] **S-10:** GitHub Actions failed PR/commit blocking deployment (FR-8 proof)
- [ ] **S-11:** Pull request comment showing `terraform plan` output
- [ ] **S-12:** Second `terraform plan` showing `No changes`
- [ ] **S-13:** Cloud Monitoring Golden Signals dashboard (Traffic, Errors, Latency, Saturation)
- [ ] **S-14:** Alert email received after triggering 3 forced errors in 5 minutes (FR-12)
- [ ] **S-15:** Cloud Billing USD 1 budget alert configuration
- [ ] **S-16:** `scripts/audit.py` terminal output showing `PASS: No unexplained HIGH/MEDIUM findings`
- [ ] **S-17:** Live Azure Static Web Apps replica URL (desktop browser)
- [ ] **S-18:** Newman / Postman test run summary showing all API tests passing

