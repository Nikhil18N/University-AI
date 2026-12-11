# 76. Widget on iPhone: no zoom-in, a header that fits, a shorter disclaimer (Dec 2026)

## What students saw

On an iPhone (Safari, the university site opened from WhatsApp, v4.20.0) the widget looked wider than the phone:
the "Let's speak your language" card, the message box and the footer were cut off on the right, and the header's
right-hand buttons were off screen.

![iPhone, v4.20.0](images/v4.20-mobile/iphone-before.png)

## Why

iOS Safari zooms the whole page in when a text field smaller than 16px gets focus, and it does not zoom back out.
The language field added in v4.20.0 (`.lf-input`) was 13.5px, and the name / mobile fields of the inline lead
form inherit their label's 0.74rem. Our `maximum-scale=1` does not help: the widget runs in an iframe on the
university site, and there the host page's viewport tag decides. The measured zoom in the screenshots (about
1.18x) is exactly 16 / 13.5. Nothing in the layout was wider than the screen; the page was zoomed.

Separately, the language button made five header buttons, and the title row was clipped (the Beta chip cut off
from 320 to 390px).

## What changed

- `styles/polish.css`: on screens up to 768px every text field, textarea and select is 16px. No student-facing
  field is designed larger, so nothing shrinks.
- `styles/official-widget.css`: up to 430px the header buttons are 34px with no gap and no divider; below 380px
  the Beta chip is hidden (the footer still says "Beta").
- The waiting placeholder is shorter: "Share your name & number above to chat".
- The disclaimer is now "SRU Buddy is AI and can make mistakes." (project owner, 10 Dec 2026). It is not
  translated, so there is one string, in `pages/ChatPage.tsx` (widget and full page); the backend test pins it.

![Header before and after](images/v4.20-mobile/header-before-after.png)
![After, 320 to 430px](images/v4.20-mobile/after.png)

## Tests

`frontend/e2e/mobile-layout.spec.ts` opens the widget at 320, 360, 375, 390 and 430px (light and dark theme) on
the language card and again on the lead form, and fails if the page scrolls sideways, a visible field is under
16px, or a header piece is off screen or clipped. On the old code it fails with "input.lf-input is 13.5px" and
".sru-widget-title-row is clipped". `MOBILE_SHOTS=<dir>` saves screenshots.

Not tested here: a real iPhone. Chromium cannot reproduce Safari's focus zoom, so the test checks the cause
(field size) instead. The keyboard and safe areas were already handled (the panel follows `visualViewport`
in `public/widget.js`; the header and input bar pad with `env(safe-area-inset-*)`) and are unchanged. The widget
keeps its light official look, so the dark runs only confirm nothing breaks.
