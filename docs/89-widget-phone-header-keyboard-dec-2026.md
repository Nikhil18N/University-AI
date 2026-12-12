# Widget on phones: Beta chip, keyboard gap, tile labels (Dec 2026, v4.20.7)

Reported on 12 Dec from a phone (Brave on Android, about 360 CSS px wide) on sru.edu.in.

## 1. The Beta chip was missing on phones narrower than 380px

`official-widget.css` hid `.sru-version-pill` at `max-width: 379px`, which covers most Android phones (360px).

Now:
- the chip shows at every width from 320px up;
- on the narrowest phones (up to 359px) the logo, title and header buttons are slightly smaller so the title and
  the chip fit;
- tapping the chip shows **"Version 4.20.7"** on the line under the title, in place of "Admissions assistant", so
  the header needs no extra width. Tap again, or wait 6 seconds, to hide it (`BetaBadge`);
- the chip keeps a finger-sized tap area around it.

## 2. With the keyboard open, part of the page showed between the chat and the keyboard

The panel was sized from `visualViewport`. Brave on Android reports that area about one toolbar (about 56px) short,
so a strip of the host page showed above the keyboard. `public/widget.js` now does three things:

1. **The keyboard resizes the page.** While the chat is open on a phone, it adds
   `interactive-widget=resizes-content` to the page's viewport meta tag. This is the setting chat apps use, and
   Chromium browsers (Chrome, Brave, Edge, Samsung Internet) honour it: the page shrinks above the keyboard. The
   page's own value is restored exactly when the chat closes. Other browsers ignore the key.
2. **The panel fills the page when the page already ends at the keyboard.** If the page's height
   (`innerHeight`) is within 80px of the visual viewport and the viewport is not scrolled, the panel uses
   `top: 0; bottom: 0` and the browser places its edges, so a short `visualViewport` report does not matter.
   Otherwise, for example Chrome's default where the keyboard covers the page, or iOS Safari, the panel follows
   `visualViewport` as before.
3. **A white backdrop sits behind the open chat on phones.** It is larger than the screen, so the page can never
   show around the chat, even in a browser not covered above.

Tests: `frontend/scripts/test-widget.mjs` checks the viewport tag is added and restored, the fill and fit cases,
and the backdrop.

## 3. A quick-start tile label broke in the middle of a word

"Special Consideratio / n" broke at 360px because the label used `overflow-wrap: anywhere`. Labels now wrap
between words only (`overflow-wrap: break-word`, `hyphens: auto`). On phones up to 400px the tile's padding, icon
and type are slightly smaller, so the longest word fits on one line.
