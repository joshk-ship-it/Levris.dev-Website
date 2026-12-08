/* Levris — Concept 3 "Switch": the hero lever.
   - Starts off, flips on shortly after load.
   - Drag it with the mouse (or a finger) left = off, right = on. It follows the pointer
     and snaps to the nearest side when released.
   - A plain click / tap, or Enter / Space, toggles it.
   Off = lever tilted left and the hero loses its color; on = lever up-right, mint glow. */

(() => {
  const btn = document.querySelector('[data-switch]');
  if (!btn) return;

  const hero = btn.closest('.hero');
  const arms = btn.querySelectorAll('[data-arm]');
  const label = btn.querySelector('[data-switch-label]');
  const OFF = -90, ON = 0, MID = (OFF + ON) / 2, PIVOT = '389 469';
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  let angle = OFF;
  let on = false;
  let frame = 0;

  const clamp = (a) => Math.max(OFF, Math.min(ON, a));
  const draw = (a) => arms.forEach((g) => g.setAttribute('transform', `rotate(${a} ${PIVOT})`));
  // ease-in-out with a little overshoot, like a real lever snapping into place
  const ease = (t) => {
    const c = 1.6;
    return t < .5
      ? (Math.pow(2 * t, 2) * ((c + 1) * 2 * t - c)) / 2
      : (Math.pow(2 * t - 2, 2) * ((c + 1) * (t * 2 - 2) + c) + 2) / 2;
  };

  // colors, label and aria follow the lever's side
  function show(state) {
    btn.setAttribute('aria-pressed', String(state));
    btn.classList.toggle('is-on', state);
    hero.classList.toggle('is-off', !state);
    if (label) label.textContent = state ? 'On' : 'Off';
  }

  function set(next) {
    on = next;
    show(on);
    cancelAnimationFrame(frame);
    const from = angle, to = on ? ON : OFF;
    if (reduce) { angle = to; draw(angle); return; }

    const start = performance.now();
    const dur = 250 + 400 * Math.abs(to - from) / (ON - OFF); // shorter trip, shorter snap
    const step = (now) => {
      const t = Math.min(1, (now - start) / dur);
      angle = from + (to - from) * ease(t);
      draw(angle);
      if (t < 1) frame = requestAnimationFrame(step);
    };
    frame = requestAnimationFrame(step);
  }

  // ---- drag ----
  let drag = null;          // { id, x, y, startAngle, moved }
  let swallowClick = false; // the click that follows a pointer gesture is already handled

  btn.addEventListener('pointerdown', (e) => {
    if (e.button !== 0) return;
    cancelAnimationFrame(frame);
    drag = { id: e.pointerId, x: e.clientX, y: e.clientY, startAngle: angle, moved: false };
    try { btn.setPointerCapture(e.pointerId); } catch { /* keep working without capture */ }
    btn.classList.add('is-dragging');
  });

  btn.addEventListener('pointermove', (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    const dx = e.clientX - drag.x;
    if (!drag.moved && Math.hypot(dx, e.clientY - drag.y) < 4) return;
    drag.moved = true;
    // a horizontal swipe of ~45% of the lever's width covers the full off -> on swing
    const perPx = (ON - OFF) / (btn.getBoundingClientRect().width * .45);
    angle = clamp(drag.startAngle + dx * perPx);
    draw(angle);
    show(angle > MID);
  });

  function release(e) {
    if (!drag || e.pointerId !== drag.id) return;
    const { moved } = drag;
    drag = null;
    btn.classList.remove('is-dragging');
    swallowClick = true;
    set(moved ? angle > MID : !on);
  }
  btn.addEventListener('pointerup', release);
  btn.addEventListener('pointercancel', release);

  // keyboard (Enter / Space) still arrives as a click
  btn.addEventListener('click', () => {
    if (swallowClick) { swallowClick = false; return; }
    set(!on);
  });

  hero.classList.add('is-off');
  setTimeout(() => { if (!on && !drag) set(true); }, 700);
})();
