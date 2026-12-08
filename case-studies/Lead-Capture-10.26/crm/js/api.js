/**
 * api.js — thin fetch wrapper around the exact endpoints defined in
 * references/lead-schema.md (v3). No endpoint, field, or behavior here
 * that isn't in that contract. Every call normalizes into:
 *
 *   {
 *     networkError: boolean,   // true = fetch() itself rejected (backend
 *                               // unreachable / CORS / offline)
 *     ok: boolean,             // true only on a real HTTP 2xx + body.status === "ok"
 *     status: number|null,     // HTTP status code, null on network error
 *     body: object|null        // parsed JSON body, null if unparsable/absent
 *   }
 *
 * Callers must branch on this shape and NEVER synthesize a success state
 * themselves — per lead-schema.md "Frontend contract" and the crm-developer
 * rule against false success states.
 */
window.CRM = window.CRM || {};

CRM.api = (function () {
  function baseUrl() {
    return (window.CRM_CONFIG && window.CRM_CONFIG.API_BASE_URL) || "";
  }

  function request(path, options) {
    var url = baseUrl() + path;
    return fetch(url, options)
      .then(function (response) {
        return response
          .json()
          .catch(function () {
            return null; // empty/non-JSON body (e.g. some network-edge responses)
          })
          .then(function (body) {
            return {
              networkError: false,
              ok: response.ok && !!body && body.status === "ok",
              status: response.status,
              body: body,
            };
          });
      })
      .catch(function () {
        // fetch() rejects on network failure / DNS / CORS / offline —
        // this is the expected path while no backend is deployed/reachable.
        return { networkError: true, ok: false, status: null, body: null };
      });
  }

  function buildQuery(params) {
    var pairs = [];
    Object.keys(params || {}).forEach(function (key) {
      var value = params[key];
      if (value === undefined || value === null || value === "") return;
      pairs.push(encodeURIComponent(key) + "=" + encodeURIComponent(value));
    });
    return pairs.length ? "?" + pairs.join("&") : "";
  }

  /** GET /api/leads — list, with optional status/inquiry_type/search filters. */
  function listLeads(filters) {
    var query = buildQuery({
      status: filters && filters.status,
      inquiry_type: filters && filters.inquiry_type,
      search: filters && filters.search,
    });
    return request("/api/leads" + query, { method: "GET" });
  }

  /** GET /api/leads/{id} — full detail incl. notes. */
  function getLead(id) {
    return request("/api/leads/" + encodeURIComponent(id), { method: "GET" });
  }

  /** PATCH /api/leads/{id} — any subset of the editable fields. */
  function updateLead(id, patch) {
    return request("/api/leads/" + encodeURIComponent(id), {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(patch),
    });
  }

  /** DELETE /api/leads/{id} — caller must have already confirmed. */
  function deleteLead(id) {
    return request("/api/leads/" + encodeURIComponent(id), { method: "DELETE" });
  }

  /** POST /api/leads/{id}/notes */
  function addNote(id, noteText) {
    return request("/api/leads/" + encodeURIComponent(id) + "/notes", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ note_text: noteText }),
    });
  }

  return {
    listLeads: listLeads,
    getLead: getLead,
    updateLead: updateLead,
    deleteLead: deleteLead,
    addNote: addNote,
  };
})();
