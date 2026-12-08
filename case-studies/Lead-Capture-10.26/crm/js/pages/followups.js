/**
 * pages/followups.js — Follow-ups section: every lead with a
 * next_follow_up_date set, sorted soonest-first, overdue/due-today
 * highlighted. Derived client-side from the same GET /api/leads response
 * used by Dashboard and All Leads — no separate endpoint exists for this.
 */
window.CRM = window.CRM || {};

CRM.pages = CRM.pages || {};
CRM.pages.followups = (function () {
  var u = CRM.utils;
  var ui = CRM.ui;

  function statusTag(lead) {
    if (u.isOverdue(lead.next_follow_up_date)) return '<span class="badge badge--overdue">Overdue</span>';
    if (u.isDueToday(lead.next_follow_up_date)) return '<span class="badge badge--due-today">Due today</span>';
    return '<span class="badge badge--upcoming">Upcoming</span>';
  }

  function tableHtml(leads) {
    var withFollowUp = leads.filter(function (lead) {
      return !!lead.next_follow_up_date;
    });
    if (!withFollowUp.length) {
      return ui.emptyBlock("No follow-ups scheduled", "Set a next follow-up date from a lead's detail page to see it listed here.");
    }
    withFollowUp.sort(function (a, b) {
      return u.parseDateOnly(a.next_follow_up_date) - u.parseDateOnly(b.next_follow_up_date);
    });
    var rows = withFollowUp
      .map(function (lead) {
        return (
          '<tr class="is-clickable" data-lead-id="' + u.escapeHtml(lead.id) + '">' +
          "<td>" + u.escapeHtml(lead.name) + "</td>" +
          '<td class="cell-muted">' + u.orDash(lead.email) + "</td>" +
          "<td>" + u.formatDateOnly(lead.next_follow_up_date) + "</td>" +
          "<td>" + statusTag(lead) + "</td>" +
          "<td><span class=\"" + u.statusBadgeClass(lead.status) + "\">" + u.escapeHtml(lead.status) + "</span></td>" +
          "</tr>"
        );
      })
      .join("");
    return (
      '<div class="table-wrap"><table class="data-table">' +
      "<thead><tr><th>Name</th><th>Email</th><th>Follow-up date</th><th>Urgency</th><th>Lead status</th></tr></thead>" +
      "<tbody>" + rows + "</tbody></table></div>"
    );
  }

  function render(container, routeCtx) {
    routeCtx.setHeader("Follow-ups", "Leads with a scheduled next follow-up date.");
    container.innerHTML = '<div class="panel">' + ui.loadingBlock("Loading follow-ups...") + "</div>";

    CRM.api.listLeads({}).then(function (result) {
      if (!CRM.router.isCurrent(routeCtx.token)) return;

      if (!result.ok) {
        container.innerHTML = '<div class="panel">' + ui.errorBlock(ui.describeFailure(result, "Couldn't load follow-ups."), "followupsRetryBtn") + "</div>";
        var retryBtn = u.qs("#followupsRetryBtn", container);
        if (retryBtn) retryBtn.addEventListener("click", function () { render(container, routeCtx); });
        return;
      }

      var leads = result.body.leads || [];
      container.innerHTML = '<div class="panel">' + tableHtml(leads) + "</div>";

      u.qsa("tr[data-lead-id]", container).forEach(function (row) {
        row.addEventListener("click", function () {
          window.location.hash = "#/leads/" + row.getAttribute("data-lead-id");
        });
      });
    });
  }

  CRM.router.register("followups", { render: render });

  return { render: render };
})();
