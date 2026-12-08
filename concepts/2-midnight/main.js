/* ==========================================================================
   Levris — site behaviour
   ========================================================================== */

// ---- Booking link ---------------------------------------------------------
// Paste the Calendly event link here, e.g.
// 'https://calendly.com/your-name/levris-discovery-call'.
// The calendar is then embedded in the booking section (#book), and every
// "Book a call" button on the page scrolls to it.
// While this is empty, the booking section shows a placeholder.
const BOOKING_URL = 'https://calendly.com/admin-levris/30min';

(() => {
  // ---- Calendly embed ----------------------------------------------------
  const slot = document.querySelector('[data-booking]');
  if (BOOKING_URL && slot) {
    const url = new URL(BOOKING_URL);
    url.searchParams.set('hide_gdpr_banner', '1');
    url.searchParams.set('background_color', 'ffffff');
    url.searchParams.set('text_color', '0b0b0d');
    url.searchParams.set('primary_color', '0b0b0d');

    slot.innerHTML = '';
    slot.classList.add('is-live');

    const script = document.createElement('script');
    script.src = 'https://assets.calendly.com/assets/external/widget.js';
    script.async = true;
    script.onload = () => {
      window.Calendly.initInlineWidget({ url: url.toString(), parentElement: slot });
    };
    script.onerror = () => {
      slot.classList.remove('is-live');
      slot.innerHTML = '<div class="booking__placeholder"><p>The calendar could not load. Use the link below to book.</p></div>';
    };
    document.head.appendChild(script);

    // Plain link to the same calendar, for anyone whose browser blocks the embed
    document.querySelectorAll('[data-booking-direct]').forEach((a) => { a.href = BOOKING_URL; a.target = '_blank'; a.rel = 'noopener'; });
    document.querySelectorAll('[data-booking-fallback]').forEach((p) => { p.hidden = false; });
  } else if (!BOOKING_URL) {
    console.warn('[Levris] BOOKING_URL is empty in main.js. The calendar placeholder is showing.');
  }

  // ---- Unfinished-content check -------------------------------------------
  const placeholders = document.querySelectorAll('.ph');
  if (placeholders.length) {
    console.warn(`[Levris] ${placeholders.length} placeholder(s) still on the page. Replace them before publishing.`);
  }

  // ---- Nav background once the page scrolls -------------------------------
  const nav = document.querySelector('[data-nav]');
  const onScroll = () => nav.classList.toggle('is-scrolled', window.scrollY > 8);
  onScroll();
  window.addEventListener('scroll', onScroll, { passive: true });

  // ---- Fade sections in as they enter the viewport ------------------------
  const items = document.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window) {
    const io = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-in');
          io.unobserve(entry.target);
        }
      });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.1 });
    items.forEach((el) => io.observe(el));
  } else {
    items.forEach((el) => el.classList.add('is-in'));
  }

  // ---- Levris mark as an 8x8 grid (booking placeholder) -------------------
  // An "L" with a node top-right; --d sets when the signal reaches each cell.
  const matrix = document.querySelector('[data-matrix]');
  if (matrix) {
    const isNode = (r, c) => r >= 2 && r <= 3 && c >= 5 && c <= 6;
    const step = (r, c) => {
      if (r >= 1 && r <= 6 && c >= 1 && c <= 2) return r - 1;   // stem: 0..5
      if (r >= 5 && r <= 6 && c >= 3 && c <= 4) return c + 3;   // foot: 6..7
      return null;
    };
    const frag = document.createDocumentFragment();
    const node = document.createElement('i');
    node.className = 'is-node';
    node.style.setProperty('--d', 9);
    frag.appendChild(node);
    for (let r = 0; r < 8; r++) {
      for (let c = 0; c < 8; c++) {
        if (isNode(r, c)) continue;
        const cell = document.createElement('i');
        const d = step(r, c);
        if (d !== null) {
          cell.className = 'is-l';
          cell.style.setProperty('--d', d);
        }
        frag.appendChild(cell);
      }
    }
    matrix.appendChild(frag);
  }

  // ---- Footer year --------------------------------------------------------
  document.querySelectorAll('[data-year]').forEach((n) => {
    n.textContent = String(new Date().getFullYear());
  });
})();
