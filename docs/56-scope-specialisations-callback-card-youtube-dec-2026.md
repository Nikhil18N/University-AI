# 56 — Admissions-only scope, M.Tech specialisation card, chips after a switch, stray callback card, YouTube (v4.19.2, 1 Dec 2026)

From a live chat (Mahesh) and a second tester's chat.

## What went wrong, and why
| Seen | Cause | Change |
| --- | --- | --- |
| "Mtech" listed the ten specialisations as text, with **Yes / No** chips | the model wrote the list; the chips came from the generic yes/no rule | a **specialisation card** (`card_service.build_specialisation_card`, the programme card's layout) and four specialisation chips. A pick ("M.Tech VLSI") is recognised as the programme plus the specialisation (`dialogue._broad_program`, `_named`), so the next step is "What would you like to explore about **M.Tech (VLSI)**?" → Fees → the degree-percentage card. The M.Tech quick fact no longer answers a pick. |
| After switching to M.Tech the chips offered **"B.Tech CSE fee and scholarship"**; tapping it said "not met" again | chips were built from `program_interest` (B.Tech CSE), a typed "M.Tech" sets `active_program` | chips use `active_program` when one is set |
| "Hi" and "Hello" got the same fixed line | the small-talk fast path always used the template (`no_llm=True`) | after the first turn the model writes small talk with the history (when the admin switch **Answers written by the AI** is on; off, the short template is kept) |
| A **"✓ Callback Requested"** card under an unrelated answer | the model re-called the callback tool; the duplicate check (before the consent gate) answered `saved, already_saved`, which was drawn as a new card. Nothing new was sent. | a result marked `already_saved` never draws a card (agent and tool runner) |
| "Explain the LED and solar cell concept for sem exam" (and "give more examples, diagrams") was answered | the off-topic rule was one line at the end of STYLE | a **SCOPE** block at the top of the system prompt: admissions only (programmes, eligibility, fees, scholarships, campus life, placements, contacts, SRU's own rules); never subject teaching, homework or exam answers, not even briefly, and not when it is "for an SRU exam"; follow-ups on such topics too. Reply: one or two friendly lines and one admissions topic. `PROMPT_VERSION` 2026-12-01.1. Also **DIRECT ANSWER FIRST** (the first sentence answers exactly what was asked). |
| The welcome message ended with "I couldn't verify every amount above" | "₹6 to ₹6.5 LPA": the first figure of a salary range was read as a ₹6 fee | `answer_check`: the first figure of a range whose last figure is LPA / Cr / per month is not a fee |
| YouTube videos opened from the widget showed **"www.youtube.com is blocked"** | the widget iframe is sandboxed; a new tab opened from it inherited the sandbox, and Chrome refuses a page that sends Cross-Origin-Opener-Policy (YouTube does) in a sandboxed tab (reproduced with Chromium) | `allow-popups-to-escape-sandbox` on the widget iframe (`frontend/public/widget.js`): links open as normal tabs; the frame still cannot navigate the host page |

If YouTube is blocked on a campus or office network, the link cannot open there whatever the widget does.

## Checked on the real model (1 Dec 2026, AI answers on)
"Hi" → "Hello" (a different, model-written reply) → "Mtech" (card + M.Tech chips) → "M.Tech VLSI" → Fees (degree
percentage card) → "how many concessions can I keep… 1 or 2 or unlimited" ("only one") → LED / solar cell question and
its follow-up (declined) → "What is the attendance rule at SRU?" (answered: 75%, condonation).

## Tests
`tests/test_v419_scope_specialisation_cards.py` (13): the card lists the ten specialisations and every click resolves to
the programme and specialisation with the fee-data tuition; picks continue with that choice; salary ranges are not
flagged, unknown fees still are; the SCOPE block; the widget sandbox; typed "Mtech" gets the card and M.Tech chips;
chips follow `active_program`; a repeated callback call sends nothing and draws no card (fails without the fix);
mid-chat greetings go to the model.

## Admin
**Answers written by the AI** (admin settings, `ai_answers`, off by default to save the free quota) decides whether
greetings and other fixed texts are written by the model. Turn it on for model-written small talk.

## "Talk to a counsellor": ring every time (24×7)
In Mahesh's chat "Talk to a counsellor" at 07:31 went straight to a callback "today at 09:00" with "Mon–Sat,
09:00–18:00": the office hours in force then were the defaults, so the panel was not rung.
* New admin setting **Ring every time (24×7)** (`connect_any_time`, **on by default**), under "Talk to a counsellor"
  rings this panel: every request rings the panel and the student waits (the wait set in the panel), at any hour.
  Off: only during the office hours; outside them the callback is arranged straight away (as before).
* `live_connect.rings_now()` decides (switch on, and 24×7 or within office hours); `/admin/live-requests` returns
  `rings_now`, and the panel's badge says "Ringing is on" / "Not ringing now: callbacks only".
* The callback lead is still saved before the panel rings, and the student still confirms the number first (P0-3).
* Tests: `test_v412_agentic_features.py` (default on; rings outside office hours; off -> office hours apply).

## Widget header and footer redesign
**Header** (`ChatPage.tsx` widget view, `styles/official-widget.css`):
* "Open full screen" removed; four tools remain (profile, fee calculator, new chat, close), Close set apart by a divider.
* 40px SRU logo badge with a presence dot (green online, pulsing amber setting up, pulsing blue thinking) instead of a
  separate "● Connected" line. The subtitle says "Admissions assistant", or what SRU Buddy is doing while busy
  ("Thinking…", the tool status); it is announced to screen readers (`aria-live="polite"`).
* The Beta chip is a quiet filled tag (no outline); title 16px semibold.
* 36px touch targets with rounded hover / pressed states and a visible keyboard focus ring; 320–379px phones get a
  slightly tighter layout so nothing overlaps (checked at 320, 340, 360, 375, 380, 400 and 420px).

**Footer:**
* The message box is one soft surface (light grey at rest, white with a blue focus ring while typing); 38px mic and send
  targets inside it; send uses the header's SRU blue and turns clearly grey when it can't send.
* The disclaimer now reads "SRU Buddy is an AI assistant and can make mistakes. Please verify important details." (the
  project owner's wording, 1 Dec 2026; was "May contain inaccuracies. Verify with official university sources."),
  with a small info mark and balanced line breaks; the credits line ("v4.19.0 Beta · Powered by" + the Student
  Ambassadors logo) is lighter, and the logo is no longer in a boxed pill.
