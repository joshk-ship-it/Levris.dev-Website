# Levris design concepts

Alternative looks for the Levris site, kept for the user to choose from. **Not deployed** (Netlify only publishes `site/`).

**To open them:** open `concepts/index.html` in the browser. It links the current site and every concept.
From a terminal: `Start-Process concepts\index.html` (PowerShell).

| Folder | Name | Look |
|---|---|---|
| `../site/` | Current | Monochrome black on white (what is live / would go live) |
| `1-dawn/` | Dawn | Lavender-to-peach sky hero, italic serif headlines (Instrument Serif), frosted-glass cards, rose accent. Motion: a sun rises behind the hero on load, the sky drifts slowly, a soft light follows the mouse (`dawn.js`), headline focuses in from a blur, service cards lift with a glass sheen on hover |
| `2-midnight/` | Midnight | Near-black, violet glow, lit horizon arc under the hero, chip labels, silver buttons. Motion: a streak of light glides along the horizon every few seconds, the headline gets one violet shimmer on load, the glow breathes, cards light up at the edge nearest the mouse (`midnight.js`) |
| `3-switch/` | Switch ★ user's favorite | Logo teal + mint, framed hero panel, bold left-aligned type, white bento cards. The big hero lever is a button: it flips on after load; drag it with the mouse or a finger (left = off, right = on; it follows the pointer and snaps to the nearest side on release), or click/tap/Enter to toggle. Off = lever tilts left, hero goes gray |

## How they're built
Each concept is a full, self-contained copy of `site/` as of 2026-12-07, plus a `theme.css` loaded after `styles.css`.
All three show a **"Tools we build with" strip that scrolls left → right** (`marquee.js`; real tools only: Claude, n8n, Make, Google Sheets, Calendly — never invented clients). Dawn also has floating glass notifications around the headline (wide screens), Midnight a light pulse running along the process steps. Blue tint toned down ~18% in Dawn and Switch (2026-12-07, user request).

Beyond `theme.css`, each concept adds small scripts: `dawn.js` (mouse light), `midnight.js` (card edge glow; plus a `.hero__sweep` span in the hero), `switch.js` (lever button `.hero__switch` in `index.html`: drag / click on-off).

Copies do **not** follow later edits to `site/`. When the user picks one, apply its `theme.css` (and any hero markup) to `site/`, then re-check the page on desktop and mobile.
