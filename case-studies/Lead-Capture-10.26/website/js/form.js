/**
 * form.js — Lead Inquiry form: client-side validation + real API submission.
 *
 * Contract: references/lead-schema.md (v1)
 *   POST /api/leads
 *   body: { name, email, phone, inquiry_type: "buy"|"sell", property_of_interest?, message? }
 *   200 -> { status: "ok", lead_id }
 *   400 -> { status: "error", message, fields: { field: msg } }
 *   500 -> { status: "error", message }
 *
 * Rules enforced here (per orchestrator contract, do not relax):
 *   - Only show success on a real 200 / status:"ok" response.
 *   - Field-level 400 errors render next to their field.
 *   - 500 / network failure shows a generic, retry-able error — never success.
 *   - No backend exists yet in this pass, so a network failure here is the
 *     EXPECTED and CORRECT behavior to display, not a bug to mask.
 */

// API endpoint is same-origin + relative so it works once a backend is
// deployed behind the same host without any frontend changes.
var LEAD_API_ENDPOINT = "/api/leads";

/**
 * Pure validation function — no DOM access — so it can be unit tested
 * directly (e.g. from Node) as well as used in the browser.
 * @param {Object} data
 * @returns {{valid: boolean, errors: Object<string,string>}}
 */
function validateLead(data) {
  var errors = {};

  if (!data.name || !String(data.name).trim()) {
    errors.name = "Please enter your full name.";
  }

  var email = data.email ? String(data.email).trim() : "";
  if (!email) {
    errors.email = "Please enter your email address.";
  } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    errors.email = "Please enter a valid email address.";
  }

  var phone = data.phone ? String(data.phone).trim() : "";
  var phoneDigits = phone.replace(/\D/g, "");
  if (!phone) {
    errors.phone = "Please enter your phone number.";
  } else if (phoneDigits.length < 7) {
    errors.phone = "Please enter a valid phone number.";
  }

  if (data.inquiry_type !== "buy" && data.inquiry_type !== "sell") {
    errors.inquiry_type = "Please select whether you want to buy or sell.";
  }

  return {
    valid: Object.keys(errors).length === 0,
    errors: errors,
  };
}

// Export for Node-based unit testing without touching the DOM path below.
if (typeof module !== "undefined" && module.exports) {
  module.exports = { validateLead: validateLead };
}

(function () {
  // Guard: in a non-browser (Node test) context, document is undefined.
  if (typeof document === "undefined") return;

  document.addEventListener("DOMContentLoaded", function () {
    var form = document.getElementById("leadForm");
    if (!form) return;

    var submitBtn = document.getElementById("leadFormSubmit");
    var submitLabel = submitBtn ? submitBtn.querySelector("[data-submit-label]") : null;
    var statusEl = document.getElementById("leadFormStatus");
    var isSubmitting = false;

    var fieldErrorEls = {
      name: document.getElementById("error-name"),
      email: document.getElementById("error-email"),
      phone: document.getElementById("error-phone"),
      inquiry_type: document.getElementById("error-inquiry_type"),
      property_of_interest: document.getElementById("error-property"),
      message: document.getElementById("error-message"),
    };

    var fieldInputEls = {
      name: document.getElementById("field-name"),
      email: document.getElementById("field-email"),
      phone: document.getElementById("field-phone"),
      property_of_interest: document.getElementById("field-property"),
      message: document.getElementById("field-message"),
    };

    function clearFieldErrors() {
      Object.keys(fieldErrorEls).forEach(function (key) {
        var el = fieldErrorEls[key];
        if (el) el.textContent = "";
      });
      Object.keys(fieldInputEls).forEach(function (key) {
        var el = fieldInputEls[key];
        if (el) el.removeAttribute("aria-invalid");
      });
    }

    function showFieldErrors(errors) {
      Object.keys(errors).forEach(function (key) {
        var el = fieldErrorEls[key];
        if (el) el.textContent = errors[key];
        var input = fieldInputEls[key];
        if (input) input.setAttribute("aria-invalid", "true");
      });
    }

    function setStatus(state, message) {
      if (!statusEl) return;
      statusEl.setAttribute("data-state", state);
      statusEl.textContent = message || "";
    }

    function setSubmitting(submitting) {
      isSubmitting = submitting;
      if (submitBtn) submitBtn.disabled = submitting;
      if (submitLabel) {
        submitLabel.textContent = submitting ? "Sending..." : "Send Inquiry";
      }
    }

    function getFormData() {
      var data = new FormData(form);
      return {
        name: (data.get("name") || "").toString().trim(),
        email: (data.get("email") || "").toString().trim(),
        phone: (data.get("phone") || "").toString().trim(),
        inquiry_type: (data.get("inquiry_type") || "").toString(),
        property_of_interest: (data.get("property_of_interest") || "").toString().trim(),
        message: (data.get("message") || "").toString().trim(),
      };
    }

    function buildPayload(data) {
      var payload = {
        name: data.name,
        email: data.email,
        phone: data.phone,
        inquiry_type: data.inquiry_type,
      };
      if (data.property_of_interest) payload.property_of_interest = data.property_of_interest;
      if (data.message) payload.message = data.message;
      return payload;
    }

    form.addEventListener("submit", function (event) {
      event.preventDefault();

      if (isSubmitting) return; // anti-double-submit guard

      clearFieldErrors();
      setStatus("idle", "");

      var data = getFormData();
      var result = validateLead(data);

      if (!result.valid) {
        showFieldErrors(result.errors);
        setStatus("error", "Please fix the highlighted fields and try again.");
        return;
      }

      setSubmitting(true);

      fetch(LEAD_API_ENDPOINT, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(buildPayload(data)),
      })
        .then(function (response) {
          return response
            .json()
            .catch(function () {
              // Non-JSON response body — fall back to a status-only object.
              return {};
            })
            .then(function (body) {
              return { response: response, body: body };
            });
        })
        .then(function (result) {
          var response = result.response;
          var body = result.body || {};

          if (response.ok && body.status === "ok") {
            setStatus("success", "Thank you — your inquiry has been received. We'll be in touch shortly.");
            form.reset();
            return;
          }

          if (response.status === 400) {
            showFieldErrors(body.fields || {});
            setStatus("error", body.message || "Please fix the highlighted fields and try again.");
            return;
          }

          // 500 or any other non-success status.
          setStatus("error", body.message || "Something went wrong submitting your inquiry. Please try again.");
        })
        .catch(function () {
          // Network failure (e.g. backend not deployed/reachable). Never show success here.
          setStatus(
            "error",
            "We couldn't reach the server to submit your inquiry. Please check your connection and try again."
          );
        })
        .finally(function () {
          setSubmitting(false);
        });
    });
  });
})();
