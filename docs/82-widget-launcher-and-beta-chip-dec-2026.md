# 82. Widget launcher polish and the Beta chip (Dec 2026)

## Version label
- The version number is no longer printed in the header, site ribbon, sidebar or chat footer.
- A single **Beta** chip (`frontend/src/components/BetaBadge.tsx`) sits where the version used to be. Tapping it shows
  `v4.x.y` next to "Beta"; tapping again (or waiting 6 seconds) hides it. The chip has a 44px-class tap area without
  looking bigger, and `aria-expanded` tells screen readers whether the version is showing.
- After release (no `-beta` in `src/version.ts`) the chip is not shown at all.
- Test: `frontend/e2e/version.spec.ts`.

## Launcher on the host page (`frontend/public/widget.js`, v3.2.0)
| Before | After | Why |
|---|---|---|
| Greeting and "Ask SRU Buddy" label shown together, overlapping | The greeting hides the label; one call-out at a time | Two competing pop-ups read as noise |
| "REGISTER / NOW" on two lines, 10px capitals on phones | "Register now", one line, 13px, 44px tall on phones | Readable at a glance; finger-sized |
| Bubble pulse and floating label animate forever | Pulse three times after 1s; label static | Constant motion distracts from the host page |
| Bubble looks the same when the chat is open | Bubble shows a close (x) while open | Clear way back on desktop |
| Label always shown, also on phones | Label on wide screens only (as documented); phones get the one-time greeting | A permanent label covers page content on small screens |
| Dismiss "x" about 24px | 32px button with hover and focus styles | Easier to hit |
| Pulse colour fixed blue | Pulse follows `data-color` | Matches custom colours |
| Non-ASCII "x" character in the file | ASCII only (`×`) | Render serves the file without a charset; the character showed as "Ã—" |
| Fallback host and example tag named Vercel | `https://srubuddy.onrender.com` | Render is the new home (docs/81) |

`prefers-reduced-motion: reduce` turns off every animation (pulse, panel and greeting entrance).

## Demo page
`/widget-demo.html` shows the embed tag for the host it is served from, and its "Open the chat" button uses
`/widget-demo.js` instead of an inline `onclick` (the site's CSP blocks inline handlers).

## Tests
- `npm run test:widget`: 26 checks (10 new: ASCII only, one-line Register, close state, three pulses, nothing infinite,
  one call-out at a time, reduced motion).
- Playwright: full suite 34 passed.
