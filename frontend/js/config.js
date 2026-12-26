// Runtime endpoint configuration for CloudOps Portfolio Lab.
// Automatically connects to the live local backend when opened on localhost/127.0.0.1.
// For cloud production, replace the fallback URLs after running `terraform apply`.
(function () {
  "use strict";
  const host = window.location.hostname;
  const isLocal = host === "127.0.0.1" || host === "localhost" || host === "";

  window.CLOUDOPS_CONFIG = isLocal
    ? {
        FEEDBACK_API_URL: "http://127.0.0.1:8080/feedback",
        DASHBOARD_URL: "http://127.0.0.1:8080",
        SITE_VERSION: "v1.0.0-local"
      }
    : {
        FEEDBACK_API_URL: "https://REGION-PROJECT_ID.cloudfunctions.net/feedback-api/feedback",
        DASHBOARD_URL: "https://cloudops-dashboard-HASH.a.run.app",
        SITE_VERSION: "v1.0.0"
      };
})();
