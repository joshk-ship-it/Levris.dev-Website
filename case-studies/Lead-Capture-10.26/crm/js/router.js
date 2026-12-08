/**
 * router.js — minimal hash router. No build step / no framework, so this
 * is a small hand-rolled switch on location.hash rather than a library.
 *
 * Routes:
 *   #/dashboard
 *   #/leads
 *   #/leads/{id}
 *   #/followups
 *   #/settings
 *
 * Each page module (js/pages/*.js) registers itself via CRM.router.register
 * and exposes a render(container, params) function. render() may run async
 * work; it must guard DOM updates with CRM.router.isCurrent(token) so a
 * fast navigation away doesn't let a stale fetch clobber the new page.
 */
window.CRM = window.CRM || {};

CRM.router = (function () {
  var pages = {};
  var currentToken = 0;

  function register(name, pageModule) {
    pages[name] = pageModule;
  }

  function isCurrent(token) {
    return token === currentToken;
  }

  function newToken() {
    currentToken += 1;
    return currentToken;
  }

  function parseHash() {
    var hash = window.location.hash || "#/dashboard";
    var path = hash.replace(/^#\/?/, "");
    var parts = path.split("/").filter(Boolean);
    var route = parts[0] || "dashboard";
    var id = parts[1];
    return { route: route, id: id };
  }

  function setActiveNav(route) {
    CRM.utils.qsa(".nav-link").forEach(function (link) {
      var isActive = link.getAttribute("data-route") === route;
      link.classList.toggle("is-active", isActive);
    });
  }

  function setHeader(title, subtitle, actionsHtml) {
    CRM.utils.qs("#pageTitle").textContent = title;
    CRM.utils.qs("#pageSubtitle").textContent = subtitle || "";
    var actions = CRM.utils.qs("#pageActions");
    actions.innerHTML = actionsHtml || "";
    document.title = title + " · Lead CRM";
  }

  function closeMobileDrawer() {
    var sidebar = CRM.utils.qs("#sidebar");
    var overlay = CRM.utils.qs("#drawerOverlay");
    if (sidebar) sidebar.classList.remove("is-open");
    if (overlay) overlay.setAttribute("hidden", "");
    var btn = CRM.utils.qs("#hamburgerBtn");
    if (btn) btn.setAttribute("aria-expanded", "false");
  }

  function resolve() {
    var parsed = parseHash();
    // "#/leads/{id}" is a sub-route of "leads" (Lead Details) but renders
    // via a separate registered page module than the "leads" list page.
    var pageKey = parsed.route === "leads" && parsed.id ? "leads-detail" : parsed.route;
    var navRoute = parsed.route; // sidebar highlights "All Leads" for both list + detail

    if (!pages[pageKey]) {
      window.location.hash = "#/dashboard";
      return;
    }

    setActiveNav(pages[navRoute] ? navRoute : "dashboard");
    closeMobileDrawer();
    var token = newToken();
    var container = CRM.utils.qs("#pageRoot");
    container.innerHTML = "";
    var page = pages[pageKey];
    page.render(container, { id: parsed.id, token: token, setHeader: setHeader });
  }

  function init() {
    window.addEventListener("hashchange", resolve);
    resolve();
  }

  return {
    register: register,
    isCurrent: isCurrent,
    init: init,
  };
})();
