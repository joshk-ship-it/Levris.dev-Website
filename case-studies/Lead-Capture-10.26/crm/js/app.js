/**
 * app.js — bootstraps the CRM shell: mobile drawer toggle, brand text from
 * config, and router init. Loaded last so every page module is already
 * registered with CRM.router by the time init() runs.
 */
(function () {
  document.addEventListener("DOMContentLoaded", function () {
    var u = CRM.utils;
    var cfg = window.CRM_CONFIG || {};

    var brandText = cfg.BUSINESS_NAME || "Lead CRM";
    var sidebarBrand = u.qs("#sidebarBrand .sidebar__brand-text");
    if (sidebarBrand) sidebarBrand.textContent = brandText;
    var topbarBrand = u.qs("#topbarBrand");
    if (topbarBrand) topbarBrand.textContent = brandText;

    var sidebar = u.qs("#sidebar");
    var overlay = u.qs("#drawerOverlay");
    var hamburgerBtn = u.qs("#hamburgerBtn");

    function openDrawer() {
      sidebar.classList.add("is-open");
      overlay.removeAttribute("hidden");
      hamburgerBtn.setAttribute("aria-expanded", "true");
    }
    function closeDrawer() {
      sidebar.classList.remove("is-open");
      overlay.setAttribute("hidden", "");
      hamburgerBtn.setAttribute("aria-expanded", "false");
    }

    if (hamburgerBtn) {
      hamburgerBtn.addEventListener("click", function () {
        if (sidebar.classList.contains("is-open")) closeDrawer();
        else openDrawer();
      });
    }
    if (overlay) {
      overlay.addEventListener("click", closeDrawer);
    }
    u.qsa(".nav-link").forEach(function (link) {
      link.addEventListener("click", closeDrawer);
    });

    CRM.router.init();
  });
})();
