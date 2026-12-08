/**
 * utils.js — small, framework-free helpers shared across pages.
 * No DOM-page-specific logic here; just pure functions + tiny DOM helpers.
 */
window.CRM = window.CRM || {};

CRM.utils = (function () {
  /** Escape user-supplied text before inserting via innerHTML.
   * Lead data (name/email/message/notes/etc.) originates from the public
   * inquiry form, so every interpolated value MUST go through this before
   * being placed in a template string that is assigned to innerHTML. */
  function escapeHtml(value) {
    if (value === null || value === undefined) return "";
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  /** Render a value or a muted em-dash placeholder if empty/nullish. */
  function orDash(value) {
    if (value === null || value === undefined || value === "") return "—";
    return escapeHtml(value);
  }

  function formatDateTime(iso) {
    if (!iso) return "—";
    var d = new Date(iso);
    if (isNaN(d.getTime())) return escapeHtml(iso);
    return d.toLocaleString(undefined, {
      year: "numeric",
      month: "short",
      day: "numeric",
      hour: "numeric",
      minute: "2-digit",
    });
  }

  /** next_follow_up_date is a date-only ISO string ("YYYY-MM-DD"). Parse it
   * as a local calendar date (no time component) so it never shifts a day
   * due to timezone conversion. */
  function parseDateOnly(dateStr) {
    if (!dateStr) return null;
    var parts = String(dateStr).slice(0, 10).split("-");
    if (parts.length !== 3) return null;
    var y = parseInt(parts[0], 10);
    var m = parseInt(parts[1], 10);
    var d = parseInt(parts[2], 10);
    if (!y || !m || !d) return null;
    return new Date(y, m - 1, d);
  }

  function formatDateOnly(dateStr) {
    var d = parseDateOnly(dateStr);
    if (!d) return "—";
    return d.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
  }

  function startOfToday() {
    var now = new Date();
    return new Date(now.getFullYear(), now.getMonth(), now.getDate());
  }

  function isOverdue(dateStr) {
    var d = parseDateOnly(dateStr);
    if (!d) return false;
    return d.getTime() < startOfToday().getTime();
  }

  function isDueToday(dateStr) {
    var d = parseDateOnly(dateStr);
    if (!d) return false;
    return d.getTime() === startOfToday().getTime();
  }

  function debounce(fn, wait) {
    var timer = null;
    return function () {
      var args = arguments;
      var ctx = this;
      if (timer) clearTimeout(timer);
      timer = setTimeout(function () {
        fn.apply(ctx, args);
      }, wait);
    };
  }

  /** Render a value as a small pill "tag" (Effix-style Tags column), or a
   * muted em-dash placeholder if empty/nullish. Display-only wrapper —
   * does not alter the underlying value. */
  function tagHtml(value) {
    if (value === null || value === undefined || value === "") return "—";
    return '<span class="tag">' + escapeHtml(value) + "</span>";
  }

  function statusBadgeClass(status) {
    var slug = String(status || "")
      .toLowerCase()
      .trim()
      .replace(/\s+/g, "-");
    return "badge badge--status-" + slug;
  }

  function qs(selector, root) {
    return (root || document).querySelector(selector);
  }

  function qsa(selector, root) {
    return Array.prototype.slice.call((root || document).querySelectorAll(selector));
  }

  function el(tag, attrs, children) {
    var node = document.createElement(tag);
    if (attrs) {
      Object.keys(attrs).forEach(function (key) {
        if (key === "class") node.className = attrs[key];
        else if (key === "text") node.textContent = attrs[key];
        else node.setAttribute(key, attrs[key]);
      });
    }
    (children || []).forEach(function (child) {
      if (child) node.appendChild(child);
    });
    return node;
  }

  return {
    escapeHtml: escapeHtml,
    orDash: orDash,
    tagHtml: tagHtml,
    formatDateTime: formatDateTime,
    formatDateOnly: formatDateOnly,
    parseDateOnly: parseDateOnly,
    isOverdue: isOverdue,
    isDueToday: isDueToday,
    debounce: debounce,
    statusBadgeClass: statusBadgeClass,
    qs: qs,
    qsa: qsa,
    el: el,
  };
})();
