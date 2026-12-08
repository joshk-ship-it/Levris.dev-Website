/* Levris — Concept 2 "Midnight": glass cards light up at the edge nearest the mouse. */

(() => {
  if (!window.matchMedia('(hover: hover)').matches) return;

  document.querySelectorAll('.niche, .final__card').forEach((card) => {
    card.addEventListener('pointermove', (e) => {
      const r = card.getBoundingClientRect();
      card.style.setProperty('--gx', `${e.clientX - r.left}px`);
      card.style.setProperty('--gy', `${e.clientY - r.top}px`);
    });
  });
})();
