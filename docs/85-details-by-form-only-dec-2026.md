# 85. Details by form only, never asked twice (Dec 2026)

App version 4.20.3-beta.1. Prompt version 2026-12-11.4 (the prompt stays under its 10,000-character budget: a line that repeated "one question at a time" was removed).

## What went wrong (11 Dec chat export)

- **Name and number asked in text, again and again.** When the browser held the student's details but the server's
  copy was missing (an earlier save had failed), every message got "Before I can help, please share your full name
  and 10-digit mobile number" as plain text, with no form to fill in.
- **The model asked for details in text.** For example "Share your board name and percentage or rank" and
  "EAPCET rank or intermediate percentage?", with no form under the reply.
- **Asked again after the marks.** After "560/1000, MPC" the scholarship steps still asked "Step 1 of 4: which
  board?" and then "are you still studying, or have you finished Intermediate?". 560 out of 1000 already says
  TS / AP Intermediate, completed.
- **The affordability flow asked two things in text in one message:** the programme and "your 10+2 marks (%) or
  entrance rank".

## The one rule

The student's name, mobile number, marks, rank and board are entered in forms. A reply never asks the student to
type them, and never asks again for a detail that is already known.

`backend/app/sru_agent/details_forms.py` is the single place that decides which form goes with a reply.

| Reply asks for | Card attached | When |
| --- | --- | --- |
| name and/or mobile number | `contact_details_form` (`missing`: `name`, `phone`) | the detail is not on the server profile |
| board | `counsellor_board_selection` | no board known |
| marks, percentage, rank, percentile | `counsellor_marks_input` | no marks known |

- Only one academic form per reply: the board first, then the marks.
- Nothing is added when a matching card is already there.
- Replies the code writes attach their card themselves: the contact gate, "talk to a counsellor" without
  details, and the "I have not saved anything yet" honesty check.
- The model's replies get the card from `forms_for_reply` (a safety net). The prompt rule FORMS ONLY
  tells the model to say "please fill in the form below".

## Marks settle the board and status

`fee_intake.infer_from_marks(known)` runs before the scholarship steps choose what to ask:

| Marks given | Board | Status |
| --- | --- | --- |
| out of 1000 | Telangana / AP State Board | completed |
| out of 470 | Telangana / AP State Board | studying (1st-year marks, projected) |
| out of 45 | IB | completed |
| any other total, or a percentage | not inferred (CBSE/ICSE and state-board slabs differ, so asked once) | completed |

What the student said is never overwritten.

The step label counts what is already known. With the marks given first, the group step is "Step 4 of 4", not
"Step 1".

## The contact form in the chat (frontend)

When a reply carries a `contact_details_form` card, `ChatPage` does one of two things:

1. **This browser already holds a valid name and number:** it saves them again with `saveStudentDetails`, removes
   the gate message, and sends the student's question again, once. A second gate for the same question shows the
   form instead, so there is never a loop.
2. **Otherwise:** it opens the inline contact form (`ChatLeadForm`) with the question held. Once the form is
   submitted, the question is sent.

`RenderCard` draws nothing for this card type, because the chat shows its own form.

On the server, a held question (`gate_pending`) is cleared once the details are complete and a real question
arrives, so a later "hi" never repeats an old question.

## Affordability flow

The flow asks one thing at a time, in a form:

- No programme yet: the UG/PG card asks for the programme.
- Programme known: a marks card asks for the marks, with no chips.

`_extract_percent` reads the form's "430 out of 470" as 91.49%. It used to read it as 43%.

## Tests

- `backend/tests/test_details_by_form_only_dec2026.py`: the model's text asks get their form; known details
  get none; the gate replies with the card and "form below"; marks out of 1000 or 470 settle the board and
  status; chat 11 (560/1000, MPC) calculates without asking again.
- Updated to the new rule: `test_scholarship_counselling_workflow.py`, `test_agentic_admission_journey.py`
  (17-19), `test_natural_conversation_branch_guidance.py` and `test_affordability_and_level_filtering.py`.
