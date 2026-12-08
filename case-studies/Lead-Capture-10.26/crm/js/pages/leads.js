/**
 * pages/leads.js — All Leads section: searchable/filterable table backed by
 * GET /api/leads. Search (name/email/phone) and the status/inquiry_type
 * filters are all sent as query params per lead-schema.md v3 — the server
 * does the matching, this page doesn't re-implement search logic.
 */
window.CRM = window.CRM || {};

CRM.pages = CRM.pages || {};
CRM.pages.leads = (function () {
  var u = CRM.utils;
  var ui = CRM.ui;

  function filtersHtml(current) {
    var statusOptions = ['<option value="">All statuses</option>']
      .concat(
        window.CRM_CONFIG.LEAD_STATUSES.map(function (s) {
          return '<option value="' + u.escapeHtml(s) + '"' + (current.status === s ? " selected" : "") + ">" + u.escapeHtml(s) + "</option>";
        })
      )
      .join("");
    var typeOptions = ['<option value="">All types</option>']
      .concat(
        window.CRM_CONFIG.INQUIRY_TYPES.map(function (t) {
          return '<option value="' + u.escapeHtml(t) + '"' + (current.inquiry_type === t ? " selected" : "") + ">" + u.escapeHtml(t.charAt(0).toUpperCase() + t.slice(1)) + "</option>";
        })
      )
      .join("");

    return (
      '<div class="filters-bar">' +
      '<div class="filter-field filter-field--grow">' +
      '<label class="form-label" for="leadsSearchInput">Search</label>' +
      '<input class="form-input" id="leadsSearchInput" type="search" placeholder="Search name, email, or phone" value="' + u.escapeHtml(current.search || "") + '" />' +
      "</div>" +
      '<div class="filter-field">' +
      '<label class="form-label" for="leadsStatusFilter">Status</label>' +
      '<select class="form-select" id="leadsStatusFilter">' + statusOptions + "</select>" +
      "</div>" +
      '<div class="filter-field">' +
      '<label class="form-label" for="leadsTypeFilter">Inquiry type</label>' +
      '<select class="form-select" id="leadsTypeFilter">' + typeOptions + "</select>" +
      "</div>" +
      "</div>"
    );
  }

  function rowHtml(lead) {
    return (
      '<tr class="is-clickable" data-lead-id="' + u.escapeHtml(lead.id) + '">' +
      "<td>" + u.escapeHtml(lead.name) +
      (lead.possible_duplicate ? ' <span class="badge badge--duplicate">Possible duplicate</span>' : "") +
      "</td>" +
      '<td class="cell-muted">' + u.orDash(lead.email) + "</td>" +
      '<td class="cell-muted">' + u.orDash(lead.phone) + "</td>" +
      "<td>" + u.tagHtml(lead.inquiry_type) + "</td>" +
      '<td class="cell-muted">' + u.orDash(lead.property_of_interest) + "</td>" +
      "<td><span class=\"" + u.statusBadgeClass(lead.status) + "\">" + u.escapeHtml(lead.status) + "</span></td>" +
      '<td class="cell-nowrap cell-muted">' + u.formatDateTime(lead.submitted_at) + "</td>" +
      '<td class="cell-muted">' + u.orDash(lead.source) + "</td>" +
      "</tr>"
    );
  }

  function tableHtml(leads) {
    if (!leads.length) {
      return ui.emptyBlock("No leads match", "Try adjusting your search or filters.");
    }
    var rows = leads.map(rowHtml).join("");
    return (
      '<div class="table-wrap"><table class="data-table">' +
      "<thead><tr><th>Name</th><th>Email</th><th>Phone</th><th>Type</th><th>Property</th><th>Status</th><th>Submitted</th><th>Source</th></tr></thead>" +
      "<tbody>" + rows + "</tbody></table></div>"
    );
  }

  function skeletonHtml() {
    var cells = "";
    for (var c = 0; c < 8; c++) cells += '<td><div class="skeleton-bar"></div></td>';
    var row = '<tr class="skeleton-row">' + cells + "</tr>";
    return (
      '<div class="table-wrap"><table class="data-table">' +
      "<thead><tr><th>Name</th><th>Email</th><th>Phone</th><th>Type</th><th>Property</th><th>Status</th><th>Submitted</th><th>Source</th></tr></thead>" +
      "<tbody>" + row + row + row + "</tbody></table></div>"
    );
  }

  function render(container, routeCtx) {
    routeCtx.setHeader("All Leads", "Search, filter, and open any inquiry.");

    var state = { search: "", status: "", inquiry_type: "" };

    container.innerHTML = '<div class="panel">' + filtersHtml(state) + '<div id="leadsResults">' + skeletonHtml() + "</div></div>";

    var resultsEl = u.qs("#leadsResults", container);

    function bindRowClicks() {
      u.qsa("tr[data-lead-id]", resultsEl).forEach(function (row) {
        row.addEventListener("click", function () {
          window.location.hash = "#/leads/" + row.getAttribute("data-lead-id");
        });
      });
    }

    function load() {
      resultsEl.innerHTML = skeletonHtml();
      CRM.api.listLeads(state).then(function (result) {
        if (!CRM.router.isCurrent(routeCtx.token)) return;

        if (!result.ok) {
          resultsEl.innerHTML = ui.errorBlock(ui.describeFailure(result, "Couldn't load leads."), "leadsRetryBtn");
          var retryBtn = u.qs("#leadsRetryBtn", resultsEl);
          if (retryBtn) retryBtn.addEventListener("click", load);
          return;
        }

        resultsEl.innerHTML = tableHtml(result.body.leads || []);
        bindRowClicks();
      });
    }

    var searchInput = u.qs("#leadsSearchInput", container);
    var statusFilter = u.qs("#leadsStatusFilter", container);
    var typeFilter = u.qs("#leadsTypeFilter", container);

    var debouncedLoad = u.debounce(function () {
      state.search = searchInput.value.trim();
      load();
    }, 350);

    searchInput.addEventListener("input", debouncedLoad);
    statusFilter.addEventListener("change", function () {
      state.status = statusFilter.value;
      load();
    });
    typeFilter.addEventListener("change", function () {
      state.inquiry_type = typeFilter.value;
      load();
    });

    load();
  }

  CRM.router.register("leads", { render: render });

  return { render: render };
})();
