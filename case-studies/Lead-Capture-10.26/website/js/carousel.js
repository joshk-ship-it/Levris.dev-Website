/**
 * carousel.js — continuously auto-flowing testimonial marquee.
 *
 * Behavior (per orchestrator redesign spec):
 *   - Cards drift sideways on their own, looping seamlessly (handled in CSS via
 *     an animated track that contains the 9 real testimonials + a duplicate,
 *     aria-hidden set — see css/styles.css `.marquee__track` / `@keyframes`).
 *   - Hovering the strip (or tabbing onto a card, via :focus-within) visibly
 *     slows the animation; the focused/hovered card gets an accent highlight.
 *     Both of those are pure CSS (:hover / :focus-within / :focus-visible) so
 *     they work even if this script fails to load.
 *   - This script adds the two things CSS alone can't do accessibly:
 *       1. An explicit, keyboard-operable Pause/Play button (mouse-only hover
 *          is not an acceptable sole control for a continuously moving region).
 *       2. Respecting prefers-reduced-motion: the animation is removed in CSS,
 *          and this script hides the now-irrelevant pause button and the
 *          aria-hidden duplicate slides so reduced-motion users get a single,
 *          static, manually-scrollable set of the 9 real testimonials.
 */
(function () {
  function initMarquee(root) {
    var toggleBtn = root.querySelector("[data-marquee-toggle]");
    var toggleLabel = toggleBtn ? toggleBtn.querySelector("[data-marquee-toggle-label]") : null;

    var reducedMotionQuery = window.matchMedia
      ? window.matchMedia("(prefers-reduced-motion: reduce)")
      : null;

    function applyReducedMotion(matches) {
      if (matches) {
        root.setAttribute("data-reduced-motion", "true");
        if (toggleBtn) toggleBtn.hidden = true;
      } else {
        root.removeAttribute("data-reduced-motion");
        if (toggleBtn) toggleBtn.hidden = false;
      }
    }

    var paused = false;
    function setPaused(next) {
      paused = next;
      root.setAttribute("data-paused", paused ? "true" : "false");
      if (toggleBtn) toggleBtn.setAttribute("aria-pressed", paused ? "true" : "false");
      if (toggleLabel) toggleLabel.textContent = paused ? "Play animation" : "Pause animation";
    }

    if (toggleBtn) {
      toggleBtn.addEventListener("click", function () {
        setPaused(!paused);
      });
    }

    setPaused(false);

    if (reducedMotionQuery) {
      applyReducedMotion(reducedMotionQuery.matches);
      if (reducedMotionQuery.addEventListener) {
        reducedMotionQuery.addEventListener("change", function (event) {
          applyReducedMotion(event.matches);
        });
      } else if (reducedMotionQuery.addListener) {
        // Safari < 14 fallback.
        reducedMotionQuery.addListener(function (event) {
          applyReducedMotion(event.matches);
        });
      }
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    var marquees = document.querySelectorAll("[data-marquee]");
    marquees.forEach(initMarquee);
  });
})();
