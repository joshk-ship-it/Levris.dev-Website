/**
 * main.js — small page-level init that doesn't belong in nav/carousel/form.
 */
(function () {
  document.addEventListener("DOMContentLoaded", function () {
    var yearEl = document.getElementById("year");
    if (yearEl) {
      yearEl.textContent = String(new Date().getFullYear());
    }
  });
})();
