/**
 * pages/settings.js — intentionally minimal per lead-schema.md "Auth (demo
 * decision)": no login/permissions system for this demo build. Read-only
 * display of the config values that make this template reusable per
 * CLAUDE.md section 2 (client-specific values are config, not hardcoded).
 */
window.CRM = window.CRM || {};

CRM.pages = CRM.pages || {};
CRM.pages.settings = (function () {
  var u = CRM.utils;

  function render(container, routeCtx) {
    routeCtx.setHeader("Settings", "Demo build settings.");
    var cfg = window.CRM_CONFIG;

    container.innerHTML =
      '<div class="panel">' +
      '<div class="panel__header"><h2 class="panel__title">Business</h2></div>' +
      '<div class="detail-field-grid">' +
      '<div class="detail-field"><p class="detail-field__label">Business name</p><p class="detail-field__value">' + u.escapeHtml(cfg.BUSINESS_NAME) + "</p></div>" +
      '<div class="detail-field"><p class="detail-field__label">Agent</p><p class="detail-field__value">' + u.escapeHtml(cfg.AGENT_NAME) + "</p></div>" +
      "</div>" +
      '<p class="form-hint" style="margin-top: var(--space-3);">These values live in crm/js/config.js and are not hardcoded elsewhere, so this template can be reused for a different client by editing one file.</p>' +
      "</div>" +
      '<div class="panel">' +
      '<div class="panel__header"><h2 class="panel__title">Access</h2></div>' +
      '<p class="detail-field__value">No login is required for this demo build — single agent, single tenant, fake/demo content, nothing deployed publicly (see references/lead-schema.md, "Auth").</p>' +
      '<div class="inline-banner inline-banner--warning" style="margin-top: var(--space-3);">If this is ever deployed for real, authentication must be added before going live. That is flagged in lead-schema.md so it isn\'t silently forgotten.</div>' +
      "</div>" +
      '<div class="panel">' +
      '<div class="panel__header"><h2 class="panel__title">Data &amp; API</h2></div>' +
      '<div class="detail-field-grid">' +
      '<div class="detail-field"><p class="detail-field__label">Contract version</p><p class="detail-field__value">' + u.escapeHtml(cfg.SCHEMA_VERSION) + "</p></div>" +
      '<div class="detail-field"><p class="detail-field__label">API base URL</p><p class="detail-field__value">' + (cfg.API_BASE_URL ? u.escapeHtml(cfg.API_BASE_URL) : "(same origin, relative)") + "</p></div>" +
      "</div>" +
      "</div>";
  }

  CRM.router.register("settings", { render: render });

  return { render: render };
})();
