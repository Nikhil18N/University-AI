# Voice typing in the widget (Dec 2026, frontend 4.20.9-beta.1)

## Why

The owner asked for the widget's mic to behave like good dictation: show the words while the student speaks, stop
when they stop, and add to the question when they tap the mic again. Before this change each speech result
**replaced** the whole box (`setWidgetInput(transcript)` in `ChatPage.tsx`), so a second tap wiped what the student
had typed or said before. Recognition was always Indian English, the browser's own pause ended it, and errors were
silent. In the embedded widget, the `alert()` for unsupported browsers was blocked by the iframe sandbox.

## What the student sees now

| Moment | Behaviour |
|---|---|
| Tap the mic | The button turns into a red stop square; a line above the box says "Listening… tap stop when you're done"; an empty box shows "Speak now…" |
| Speaking | The words appear in the box as they are recognised (interim results), **after** whatever was already there |
| Stopping | A tap on stop ends it. On phones the browser also ends after a pause. On computers recognition keeps listening through short pauses and ends after about 3 s without new words, or after 60 s at most |
| Tap again | The new words are added after the earlier ones; nothing is removed |
| Typing or sending | Ends voice typing at once; a late result never refills the box |
| Language | The student's chat language (the language of the latest reply, else their saved preference): `te-IN`, `hi-IN`, `ta-IN`, `kn-IN`, `ml-IN`, `mr-IN`, `bn-IN`, `gu-IN`, `ur-IN`, `ne-NP`, otherwise `en-IN`. If the browser refuses the language it retries once in English and says so |
| Problems | A short reason above the box for 7 s: nothing heard, microphone blocked, no microphone, no internet, or a general failure |
| No speech recognition (Firefox) | No mic button |

Words are kept exactly as the browser recognised them (no rewriting).

## Code

- `frontend/src/utils/voiceTyping.ts`: the behaviour, framework-free (`createVoiceTyping`, `speechLangFor`,
  `transcriptOf`, `joinDictation`). Each listening turn has an id; results from an older turn, or after
  cancel, are ignored. Empty results (seen on iOS) never erase what was heard. If the browser never sends its end
  event after a stop, the turn finishes after 1.5 s anyway.
- `frontend/src/hooks/useVoiceTyping.ts`: React wrapper. Phones and tablets use non-continuous recognition (Android
  repeats words in continuous mode); computers use continuous recognition with the silence timer.
- `frontend/src/components/VoiceTypingButton.tsx`: the mic / stop button and the status line (`role="status"`,
  always in the page so screen readers announce changes).
- `ChatPage.tsx`: one hook serves both the widget box and the portal page box. The mic is disabled while the
  contact form is shown and while an answer is coming, like the box itself.
- Texts: `voice.*` keys in `frontend/src/i18n/catalog/en-Latn.json`. Other languages show English for these keys
  until `scripts/i18n/generate_ui_catalog.py` is run again.
- The widget iframe already allows the microphone (`frame.allow = "microphone; …"` in `public/widget.js`); the
  host page must not block it with its own `Permissions-Policy`.

The unused `components/ChatInput.tsx` and `ChatInput.css` (not imported anywhere; an older second mic) were removed,
with their two leftover rules in `styles/polish.css`.

## Privacy

SRU Buddy does not receive or store audio. The browser sends it to its own speech service and gives the page text
only (`security/DATA_PRIVACY.md`, personal data inventory).

## Tests

- `npm run test:voice` (`frontend/scripts/test-voice.mjs`, part of `npm test`): appending across turns, live
  preview, empty results, silence and tap stops, missing end event, cancel and late results, language and English
  retry, error mapping.
- `frontend/e2e/voice-typing.spec.ts`: the same in the widget with a stand-in recogniser, on a 390 px Android phone
  and a 1280 px laptop, plus the student's language (`te-IN`) and browsers without speech recognition.
- Not testable here: a real microphone and the browsers' speech services. Check on a real Android phone, an iPhone
  and a laptop after deploy.
