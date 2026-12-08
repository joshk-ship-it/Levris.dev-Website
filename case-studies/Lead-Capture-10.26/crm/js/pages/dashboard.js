/**
 * pages/dashboard.js — Dashboard section.
 *
 * All four summary metrics are computed client-side from the single real
 * GET /api/leads response (lead-schema.md v3 has no separate metrics
 * endpoint by design). Nothing here is hardcoded: an empty leads array
 * produces real zeros plus an explicit empty state, never fabricated
 * numbers.
 *
 * Metric definitions (documented here since the schema doesn't define them):
 *   - Total leads: leads.length
 *   - New leads: status === "New"
 *   - Needing follow-up: next_follow_up_date is set, is due today or
 *     overdue, and the lead isn't Closed
 *   - Viewings scheduled: status === "Viewing Scheduled"
 */
window.CRM = window.CRM || {};

CRM.pages = CRM.pages || {};
CRM.pages.dashboard = (function () {
  var u = CRM.utils;
  var ui = CRM.ui;

  function computeMetrics(leads) {
    var total = leads.length;
    var newCount = 0;
    var followUpCount = 0;
    var viewingCount = 0;
    leads.forEach(function (lead) {
      if (lead.status === "New") newCount += 1;
      if (lead.status === "Viewing Scheduled") viewingCount += 1;
      if (
        lead.next_follow_up_date &&
        lead.status !== "Closed" &&
        (u.isOverdue(lead.next_follow_up_date) || u.isDueToday(lead.next_follow_up_date))
      ) {
        followUpCount += 1;
      }
    });
    return { total: total, newCount: newCount, followUpCount: followUpCount, viewingCount: viewingCount };
  }

  // Static, trusted SVG markup (not user data) for the stat-card icons —
  // visual only, same stroke style as the sidebar nav icons.
  var ICONS = {
    total: '<svg viewBox="0 0 20 20" width="16" height="16"><path d="M3 5h14M3 10h14M3 15h9" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>',
    newLead: '<svg viewBox="0 0 20 20" width="16" height="16"><path d="M10 3l1.9 4.2 4.6.5-3.4 3.2.9 4.5L10 13.2l-4 2.2.9-4.5-3.4-3.2 4.6-.5L10 3z" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linejoin="round"/></svg>',
    followUp: '<svg viewBox="0 0 20 20" width="16" height="16"><circle cx="10" cy="10" r="7" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M10 6.5V10l2.5 2" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>',
    viewing: '<svg viewBox="0 0 20 20" width="16" height="16"><rect x="3" y="4.5" width="14" height="12" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M3 8.5h14M7 3v3M13 3v3" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>',
  };

  /* Progress-bar chips (Effix-style) show each metric as a share of total
   * leads. This is purely a visual ratio on top of the metrics already
   * computed in computeMetrics() above -- no new/different numbers. The
   * Total Leads card has no ratio to show against itself, so it's omitted
   * there per the brief ("omit the bar where a ratio genuinely doesn't
   * make sense"). */
  function cardsHtml(metrics) {
    var total = metrics.total;
    function pct(n) {
      return total > 0 ? (n / total) * 100 : 0;
    }
    return (
      '<div class="cards-grid">' +
      card({ label: "Total Leads", value: metrics.total, hint: "All inquiries received", icon: ICONS.total }) +
      card({
        label: "New Leads",
        value: metrics.newCount,
        hint: "Not yet contacted",
        icon: ICONS.newLead,
        barPercent: pct(metrics.newCount),
        barColorVar: "--color-accent",
      }) +
      card({
        label: "Needing Follow-up",
        value: metrics.followUpCount,
        hint: "Follow-up due today or overdue",
        icon: ICONS.followUp,
        barPercent: pct(metrics.followUpCount),
        barColorVar: "--color-warning",
      }) +
      card({
        label: "Viewings Scheduled",
        value: metrics.viewingCount,
        hint: "Active scheduled viewings",
        icon: ICONS.viewing,
        barPercent: pct(metrics.viewingCount),
        barColorVar: "--color-violet-text",
      }) +
      "</div>"
    );
  }

  function card(opts) {
    var barHtml = "";
    if (typeof opts.barPercent === "number") {
      var pct = Math.max(0, Math.min(100, opts.barPercent));
      barHtml =
        '<div class="card__bar" role="img" aria-label="' +
        u.escapeHtml(Math.round(pct) + "% of total leads") +
        '"><div class="card__bar-fill" style="width:' + pct + "%; background: var(" + opts.barColorVar + ');"></div></div>';
    }
    return (
      '<div class="card">' +
      '<div class="card__top"><span class="card__icon" aria-hidden="true">' + opts.icon + "</span>" +
      '<p class="card__label">' + u.escapeHtml(opts.label) + "</p></div>" +
      '<p class="card__value">' + u.escapeHtml(opts.value) + "</p>" +
      barHtml +
      '<p class="card__hint">' + u.escapeHtml(opts.hint) + "</p>" +
      "</div>"
    );
  }

  function recentLeadsHtml(leads) {
    if (!leads.length) {
      return ui.emptyBlock("No leads yet", "New inquiries submitted on the website will appear here.");
    }
    var sorted = leads.slice().sort(function (a, b) {
      return new Date(b.submitted_at) - new Date(a.submitted_at);
    });
    var rows = sorted
      .slice(0, 5)
      .map(function (lead) {
        return (
          '<tr class="is-clickable" data-lead-id="' + u.escapeHtml(lead.id) + '">' +
          "<td>" + u.escapeHtml(lead.name) +
          (lead.possible_duplicate ? ' <span class="badge badge--duplicate">Possible duplicate</span>' : "") +
          "</td>" +
          "<td class=\"cell-muted\">" + u.orDash(lead.email) + "</td>" +
          "<td>" + ('<span class="' + u.statusBadgeClass(lead.status) + '">' + u.escapeHtml(lead.status) + "</span>") + "</td>" +
          '<td class="cell-nowrap cell-muted">' + u.formatDateTime(lead.submitted_at) + "</td>" +
          "</tr>"
        );
      })
      .join("");
    return (
      '<div class="table-wrap"><table class="data-table">' +
      "<thead><tr><th>Name</th><th>Email</th><th>Status</th><th>Submitted</th></tr></thead>" +
      "<tbody>" + rows + "</tbody></table></div>"
    );
  }

  function upcomingFollowUpsHtml(leads) {
    var withFollowUp = leads.filter(function (lead) {
      return !!lead.next_follow_up_date;
    });
    if (!withFollowUp.length) {
      return ui.emptyBlock("No follow-ups scheduled", "Set a next follow-up date on a lead to see it here.");
    }
    withFollowUp.sort(function (a, b) {
      return u.parseDateOnly(a.next_follow_up_date) - u.parseDateOnly(b.next_follow_up_date);
    });
    var rows = withFollowUp
      .slice(0, 5)
      .map(function (lead) {
        var badge = u.isOverdue(lead.next_follow_up_date)
          ? '<span class="badge badge--overdue">Overdue</span>'
          : u.isDueToday(lead.next_follow_up_date)
          ? '<span class="badge badge--due-today">Due today</span>'
          : '<span class="badge badge--upcoming">Upcoming</span>';
        return (
          '<tr class="is-clickable" data-lead-id="' + u.escapeHtml(lead.id) + '">' +
          "<td>" + u.escapeHtml(lead.name) + "</td>" +
          "<td>" + u.formatDateOnly(lead.next_follow_up_date) + "</td>" +
          "<td>" + badge + "</td>" +
          "</tr>"
        );
      })
      .join("");
    return (
      '<div class="table-wrap"><table class="data-table">' +
      "<thead><tr><th>Name</th><th>Follow-up date</th><th>Status</th></tr></thead>" +
      "<tbody>" + rows + "</tbody></table></div>"
    );
  }

  function bindRowClicks(container) {
    u.qsa("tr[data-lead-id]", container).forEach(function (row) {
      row.addEventListener("click", function () {
        window.location.hash = "#/leads/" + row.getAttribute("data-lead-id");
      });
    });
  }

  function render(container, routeCtx) {
    routeCtx.setHeader("Dashboard", "Overview of all buyer and seller inquiries.");
    container.innerHTML = ui.loadingBlock("Loading dashboard...");

    CRM.api.listLeads({}).then(function (result) {
      if (!CRM.router.isCurrent(routeCtx.token)) return;

      if (!result.ok) {
        container.innerHTML = ui.errorBlock(ui.describeFailure(result, "Couldn't load dashboard data."), "dashboardRetryBtn");
        var retryBtn = u.qs("#dashboardRetryBtn", container);
        if (retryBtn) retryBtn.addEventListener("click", function () { render(container, routeCtx); });
        return;
      }

      var leads = result.body.leads || [];
      var metrics = computeMetrics(leads);

      container.innerHTML =
        cardsHtml(metrics) +
        '<div class="panels-row">' +
        '<div class="panel"><div class="panel__header"><h2 class="panel__title">Recent Leads</h2>' +
        '<a class="btn btn--ghost btn--sm" href="#/leads">View all</a></div>' +
        recentLeadsHtml(leads) +
        "</div>" +
        '<div class="panel"><div class="panel__header"><h2 class="panel__title">Upcoming Follow-ups</h2>' +
        '<a class="btn btn--ghost btn--sm" href="#/followups">View all</a></div>' +
        upcomingFollowUpsHtml(leads) +
        "</div>" +
        "</div>";

      bindRowClicks(container);
    });
  }

  CRM.router.register("dashboard", { render: render });

  return { render: render };
})();
