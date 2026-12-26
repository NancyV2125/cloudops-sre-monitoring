(function () {
  "use strict";

  const EMAIL_REGEX = /^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$/;
  const config = window.CLOUDOPS_CONFIG || {};

  // Update version & dashboard link from runtime config
  const versionEl = document.getElementById("site-version");
  if (versionEl && config.SITE_VERSION) {
    versionEl.textContent = config.SITE_VERSION;
  }
  const dashLink = document.querySelector("[data-dashboard-link]");
  if (dashLink && config.DASHBOARD_URL) {
    dashLink.href = config.DASHBOARD_URL;
  }

  // Mobile navigation toggle
  const navToggle = document.querySelector(".nav-toggle");
  const nav = document.getElementById("primary-nav");
  if (navToggle && nav) {
    navToggle.addEventListener("click", function () {
      const expanded = navToggle.getAttribute("aria-expanded") === "true";
      navToggle.setAttribute("aria-expanded", String(!expanded));
      nav.classList.toggle("open", !expanded);
    });
    nav.querySelectorAll("a").forEach(function (link) {
      link.addEventListener("click", function () {
        navToggle.setAttribute("aria-expanded", "false");
        nav.classList.remove("open");
      });
    });
  }

  // Contact form handling & client-side validation
  const form = document.getElementById("feedback-form");
  if (!form) {
    return;
  }

  const nameInput = document.getElementById("name");
  const emailInput = document.getElementById("email");
  const messageInput = document.getElementById("message");
  const charCount = document.getElementById("char-count");
  const submitBtn = document.getElementById("submit-btn");
  const statusBox = document.getElementById("form-status");

  function setFieldError(input, errorId, message) {
    const errorEl = document.getElementById(errorId);
    if (!errorEl) {
      return;
    }
    if (message) {
      input.setAttribute("aria-invalid", "true");
      errorEl.textContent = message;
      errorEl.hidden = false;
    } else {
      input.removeAttribute("aria-invalid");
      errorEl.textContent = "";
      errorEl.hidden = true;
    }
  }

  function showStatus(type, text) {
    statusBox.className = "form-status " + type;
    statusBox.textContent = text;
    statusBox.hidden = false;
  }

  function clearStatus() {
    statusBox.hidden = true;
    statusBox.textContent = "";
    statusBox.className = "form-status";
  }

  function validateName() {
    const val = nameInput.value.trim();
    if (!val) {
      setFieldError(nameInput, "name-error", "Please enter your name (2 to 80 characters).");
      return false;
    }
    if (val.length < 2 || val.length > 80) {
      setFieldError(nameInput, "name-error", "Name must be between 2 and 80 characters.");
      return false;
    }
    setFieldError(nameInput, "name-error", "");
    return true;
  }

  function validateEmail() {
    const val = emailInput.value.trim();
    if (!val) {
      setFieldError(emailInput, "email-error", "Please enter your email address.");
      return false;
    }
    if (val.length > 254 || !EMAIL_REGEX.test(val)) {
      setFieldError(emailInput, "email-error", "Please enter a valid email address (e.g. name@example.com).");
      return false;
    }
    setFieldError(emailInput, "email-error", "");
    return true;
  }

  function validateMessage() {
    const val = messageInput.value.trim();
    if (!val) {
      setFieldError(messageInput, "message-error", "Please enter a message before submitting.");
      return false;
    }
    if (val.length > 1000) {
      setFieldError(messageInput, "message-error", "Message must not exceed 1000 characters.");
      return false;
    }
    setFieldError(messageInput, "message-error", "");
    return true;
  }

  function updateCharCount() {
    const len = messageInput.value.length;
    charCount.textContent = len + " / 1000";
  }

  nameInput.addEventListener("blur", validateName);
  emailInput.addEventListener("blur", validateEmail);
  messageInput.addEventListener("blur", validateMessage);
  messageInput.addEventListener("input", function () {
    updateCharCount();
    if (messageInput.getAttribute("aria-invalid") === "true") {
      validateMessage();
    }
  });
  nameInput.addEventListener("input", function () {
    if (nameInput.getAttribute("aria-invalid") === "true") {
      validateName();
    }
  });
  emailInput.addEventListener("input", function () {
    if (emailInput.getAttribute("aria-invalid") === "true") {
      validateEmail();
    }
  });

  updateCharCount();

  form.addEventListener("submit", async function (event) {
    event.preventDefault();
    clearStatus();

    const okName = validateName();
    const okEmail = validateEmail();
    const okMessage = validateMessage();
    if (!okName || !okEmail || !okMessage) {
      showStatus("error", "Please fix the highlighted fields before submitting.");
      const firstInvalid = form.querySelector("[aria-invalid='true']");
      if (firstInvalid) {
        firstInvalid.focus();
      }
      return;
    }

    const endpoint = config.FEEDBACK_API_URL;
    if (!endpoint || endpoint.includes("PROJECT_ID")) {
      showStatus(
        "error",
        "Feedback API URL is not configured yet. Deploy the backend and update frontend/js/config.js."
      );
      return;
    }

    const payload = {
      name: nameInput.value.trim(),
      email: emailInput.value.trim(),
      message: messageInput.value.trim()
    };

    submitBtn.disabled = true;
    submitBtn.textContent = "Sending...";

    try {
      const response = await fetch(endpoint, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json"
        },
        body: JSON.stringify(payload)
      });

      let body = {};
      try {
        body = await response.json();
      } catch (_) {
        body = {};
      }

      if (response.status === 201) {
        showStatus(
          "success",
          "Thank you! Your feedback has been recorded (Reference ID: " +
            (body.message_id || "confirmed") +
            ")."
        );
        form.reset();
        updateCharCount();
      } else if (response.status === 429) {
        showStatus(
          "error",
          body.error || "Too many submissions from your network. Please try again in a few minutes."
        );
      } else if (response.status === 400) {
        showStatus(
          "error",
          body.error || "Invalid input. Please check your entries and try again."
        );
      } else {
        showStatus(
          "error",
          "The feedback service encountered an unexpected error. Please try again later."
        );
      }
    } catch (_) {
      showStatus(
        "error",
        "Unable to reach the feedback service. Please check your network connection and try again."
      );
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = "Submit Feedback";
    }
  });
})();

