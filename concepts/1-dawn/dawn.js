/* Levris — Concept 1 "Dawn": a soft light follows the mouse across the hero sky. */

(() => {
  const hero = document.querySelector('.hero');
  if (!hero || !window.matchMedia('(hover: hover)').matches) return;

  hero.addEventListener('pointermove', (e) => {
    if (e.pointerType !== 'mouse') return;
    const r = hero.getBoundingClientRect();
    hero.style.setProperty('--mx', `${e.clientX - r.left}px`);
    hero.style.setProperty('--my', `${e.clientY - r.top}px`);
    hero.classList.add('is-lit');
  });
  hero.addEventListener('pointerleave', () => hero.classList.remove('is-lit'));
})();
