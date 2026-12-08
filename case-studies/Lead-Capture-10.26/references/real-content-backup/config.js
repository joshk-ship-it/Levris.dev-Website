/**
 * config.js — client-specific / environment-specific values, isolated here
 * per CLAUDE.md section 2 ("client-specific values are parameters/config,
 * not hardcoded into scripts"). Nothing elsewhere in crm/js should hardcode
 * a business name or API origin — read it from here.
 */
window.CRM_CONFIG = {
  // Same-origin + relative by default, same convention as website/js/form.js,
  // so this works unchanged once the CRM is served from behind the same host
  // as the backend. If the CRM is served from a different origin/port during
  // local development (e.g. CRM on :5500, FastAPI on :8000), set this to the
  // backend's full origin, e.g. "http://localhost:8000".
  API_BASE_URL: "",

  // Display-only labels. Update per client; nothing else in the CRM
  // hardcodes a business/agent name.
  BUSINESS_NAME: "Adam Rapoport Real Estate",
  AGENT_NAME: "Adam Rapoport",

  // Confirmed statuses — references/lead-schema.md "Lead statuses (confirmed)".
  // If this list ever changes, lead-schema.md must change first.
  LEAD_STATUSES: ["New", "Contacted", "Viewing Scheduled", "Closed"],
  INQUIRY_TYPES: ["buy", "sell"],

  SCHEMA_VERSION: "lead-schema.md v3",
};
