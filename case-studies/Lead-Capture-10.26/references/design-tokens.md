# Shared Dark Design Tokens (v1)

Set by the orchestrator so the website redesign and CRM redesign land as one
consistent visual system instead of two subagents independently guessing at
dark-theme colors. Derived from the user-supplied references:
- Website main-site reference: AgentVet.ai (images 1–3) — near-black bg,
  bold large type, pill tags/buttons, subtle-border cards, teal/cyan +
  violet gradient accents, thin progress-bar stat chips.
- Website lead-inquiry reference: Codesync.ai contact section (image 4) —
  dark teal card panels, grid background texture, rounded inputs.
- CRM reference: Effix dashboard (image 5) — light in the original
  screenshot, but the user explicitly asked for a **dark** version of this
  layout pattern (sidebar + stat cards with progress bars + data table +
  side activity/to-do panel), restyled with the tokens below instead of
  Effix's own light palette.

Both `website/css/styles.css` and `crm/css/styles.css` should define these
as CSS custom properties under `:root` with these exact values, so a future
single-file brand tweak updates both. Component-specific tokens (spacing,
radius, shadow) can stay as each already has them — only the color tokens
need to match exactly.

```css
:root {
  /* Surfaces */
  --color-bg: #0a0a0f;              /* page background, near-black */
  --color-surface: #15151d;          /* card / panel background */
  --color-surface-raised: #1c1c26;   /* nested card, modal, hovered row */
  --color-border: rgba(255, 255, 255, 0.08);
  --color-border-strong: rgba(255, 255, 255, 0.14);

  /* Text */
  --color-text-primary: #f4f4f6;
  --color-text-secondary: #9a9aa6;
  --color-text-tertiary: #6b6b76;    /* DECORATIVE/placeholder use only — ~3.75:1 on --color-bg, FAILS WCAG AA for real body text (found by website-developer on .brand__sub/.lead-form__optional/.site-footer__note, fixed by switching those to --color-text-secondary). Never use for actual content; --color-text-secondary (7.1:1) is the floor for anything a user needs to read. */

  /* Accent (real-estate-appropriate: restrained teal, not neon) */
  --color-accent: #2dd4bf;           /* teal — primary interactive accent */
  --color-accent-strong: #14b8a6;    /* hover/active state of accent */
  --color-accent-soft: rgba(45, 212, 191, 0.12); /* accent-tinted bg chip */
  --color-violet: #8b5cf6;           /* secondary accent for gradient text only */
  --color-violet-soft: rgba(139, 92, 246, 0.12);  /* tinted bg, matches the accent/success/warning/danger -soft pattern */
  --color-violet-text: #a78bfa;      /* lighter violet for TEXT on --color-violet-soft specifically — #8b5cf6 text on its own 12% tint is ~4.0:1 (fails AA for small text); this is ~6.2:1 (passes) */

  /* Status (lead statuses / form states — same across website + CRM) */
  --color-success: #34d399;
  --color-success-bg: rgba(52, 211, 153, 0.12);
  --color-warning: #fbbf24;
  --color-warning-bg: rgba(251, 191, 36, 0.12);
  --color-danger: #f87171;
  --color-danger-bg: rgba(248, 113, 113, 0.12);
}
```

Usage notes:
- Gradient headline text (AgentVet-style) uses `--color-accent` → `--color-violet`, sparingly — one headline per page, not every heading.
- Cards: `--color-surface` background, 1px `--color-border`, slightly lighter `--color-border-strong` on hover.
- Pills/tags/badges (inquiry type, lead status, nav "newest/top rated" style toggles): rounded-full, `--color-surface-raised` background, `--color-text-secondary` text, `--color-accent-soft` background + `--color-accent` text when active/selected.
- Progress-bar stat chips (Effix-style, for CRM dashboard cards): thin rounded bar, `--color-border` track, `--color-accent` (or status color where relevant, e.g. success for closed-won-ish states) fill.
- Lead status color mapping (CRM): `New` → accent, `Contacted` → warning, `Viewing Scheduled` → violet, `Closed` → success. Keep this mapping consistent anywhere status is shown as a colored pill.

## Status
v2 (2026-10-25): added `--color-violet-soft` / `--color-violet-text`, proposed by crm-developer for the "Viewing Scheduled" status badge (fixes a real AA contrast failure with `--color-violet` text at small size) and approved by the orchestrator. If a subagent finds a token insufficient, propose the addition here rather than inventing an untracked one-off color.
