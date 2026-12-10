# Streaming froze the server on a cited handbook file name (Dec 2026)

## What was wrong

- While an answer streams, `citations.safe_stream_cut()` holds back an unfinished source marker such as `[Pa3f`, so
  the student never sees half an id. It runs on every streamed chunk, on the event loop.
- Its pattern was `\[(?:source:\s*)?(?:[a-z0-9_.\-]+(?:SEP)?)*$`: a repeated group inside a repeated group. When the
  text after a `[` did not reach the end (the marker was already closed), the regex engine tried every way to split
  the id into pieces before giving up. The time grows about 4 times with every 2 extra characters:

  | id length | one call |
  |---|---|
  | 15 characters | 4 ms |
  | 21 characters | 274 ms |
  | 25 characters | 3.1 s |
  | 42 characters, e.g. `12_strengths_faculty_and_visits_nov2026.md` | about 38 days (extrapolated) |

- Since 4 Dec 2026 the model may cite handbook files by name, e.g. `[12_strengths_faculty_and_visits_nov2026.md]`.
  The regex runs in C and holds Python's lock, so one such answer froze the whole process: every student's chat,
  `/health` and timeouts. Students would see timeouts, and Render could restart the service as unresponsive.
- Found while finding out why the CI live eval was cancelled at 40 minutes. A stack dump of the stuck run showed the
  main thread inside `safe_stream_cut` (`citations.py:58`) for the item `ctx-placement-followup`.

## What changed

- `backend/app/sru_agent/citations.py`:
  - The tail pattern is written so an id can end only at a separator (`,` `;` `|`) or at the end of the text.
    Each character can then be read one way only, so matching takes linear time.
  - Only the last `[` in the window is checked. `[` cannot be part of an id, so no earlier `[` can start a tail
    that runs to the end.
  - Behaviour is unchanged: on 533,760 random strings the new function returns exactly what the old one did,
    including the old `$` matching before one final newline.
- **Speed:** a 42-character file name, checked at every cut point of the sentence, now takes 0.2 ms in total.
- **End to end:** the eval item that froze (`ctx-placement-followup`) now passes on the real model. It ran with
  `ctx-name` and `ctx-hostel-followup`: all three in 25 s.

## Tests

`backend/tests/test_citations.py`:

- **Long names in a child process.** Long file names, a 150-character name and a long fact id, at every cut point,
  run in a child process with a 30 s limit. A regression therefore fails the test instead of hanging the test run.
  Against the old pattern this test fails at 30 s.
- **Unfinished markers are still held back:** a file name, `[Pa3f1, P`, `[source: Pa3`, a fact id, and a trailing
  separator.
- **Closed markers and ordinary brackets are not held back,** e.g. `[Admissions page]`.

## Checked for the same problem

The other repeated groups in `backend/app` need a fixed word or separator on each pass (e.g. `(?:\s+(?:about|with))*`,
`[a-z0-9]+(?:[.\-][a-z0-9]+)*`), so the engine cannot split the same text in more than one way.
