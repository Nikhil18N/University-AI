# 50 — P0-2: tool arguments come from the student (v4.19.0-beta.1, 30 Nov 2026)

## Problem (LV06)
After "Calculate my scholarship" the model called a tool with **94%** marks that the student never typed.
Since v4.17.0 the fee, eligibility and comparison tools already ignored a score the student had not given. Two holes
remained:

1. `remember_student_details` saved whatever the model passed (marks, EAPCET rank, JEE percentile, IB score, name,
   phone). An invented 94% became a *saved* value, and every later tool trusted saved values.
2. Lead requests (`request_counsellor_callback`, `request_campus_visit_callback`) accepted any name or number the
   model passed, not only what the student typed or had on file.

Also, when a tool ignored a score it did so silently, so the model's reply could still mention the made-up value.

## Change
* `tools._student_words` / `_said_numbers`: what the student typed in this conversation, with the percentages it
  implies ("940 out of 1000" or "940/1000" → 94; marks out of 1000 → their percentage).
* `_student_scores` (fee, eligibility, comparison) uses them, records every dropped score, and accepts a ±0.5 point
  rounding difference for percentages.
* `remember_student_details` saves a score, name or phone only when the student said it (or it is already saved).
* `_save_lead` uses a name or number only when it was typed in this chat or is already on file; otherwise it asks.
* Every tool result whose input contained such a value now carries `ignored_values` and an `ignored_note` telling the
  model not to state or assume it and to ask the student instead.
* Telemetry: `turn_telemetry.response_meta.dropped_args` lists which tool argument was dropped (names only, never
  the value). No schema change.

## What did not change
* Values from the marks card, the academic details form and the contact form are saved to the profile before tools
  run, so they count as "saved" and are used as before.
* Programme, board, city and language are still inferred by the model (they are choices, not personal scores).
* No new dependency, no API change.

## Tests
`backend/tests/test_v419_tool_arg_grounding.py` (13 tests): invented marks not saved and the model told; typed marks,
marks out of 1000 and marks from an earlier turn saved; invented name and phone not saved; typed ones saved; the fee
and eligibility tools report a dropped score; notes do not leak into the next tool call; a callback with an invented
number is refused, one with the typed details is saved; `dropped_args` reaches telemetry.

## Performance impact
A regular-expression scan of the student's messages per tool call: microseconds. No extra model call.

## Rollback
Revert this PR. Saved profiles are unaffected (this change only stops new unsourced values being saved).

## Known limits
* A name the model transliterates (typed in Telugu script, passed in Latin letters) is treated as not given, so the
  student is asked to type it. This is deliberate: asking once is cheaper than a lead with the wrong name.
* The real-model effect is measured with `evals/run_eval.py` (items `tool-no-marks`, `tool-with-marks`,
  `ctx-no-repeat-marks`); see the P0 progress report.
