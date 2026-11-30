# 51 — P0-3: requests are sent only after the student confirms (v4.19.0-beta.1, 30 Nov 2026)

## Problem (LV07)
A campus-visit request was sent to the admissions team although the student had not confirmed it. The lead tools
took `consent=true` from the model, and the rule path saved a request as soon as a name and number were known
(including a number already on file).

## Change
* `tools._save_lead` (callback and campus-visit requests) sends nothing until `tools.lead_confirmed(...)` is true:
  * the student tapped an explicit action button (`source == "button"`, e.g. **Yes, send it**), or
  * the student's message says yes (`_CONFIRM_YES`: yes / ok / sure / send it / confirm / haan / avunu / sare …) to
    the confirmation asked in the **previous turn**, for the **same request type and number**.
  Otherwise it stores the waiting request (`confirm_lead` in the conversation state, with the number's last four
  digits and the turn) and returns `needs_confirmation` with an instruction for the model to ask one short question
  and not to say anything was sent.
* The agent's own flows ask the same question with the chips **Yes, send it** / **Change my number** / **No, not now**:
  the rule path for callbacks and visits, and "Talk to a counsellor" (the live connect starts only after the yes).
* "No" / "not now" to the question clears the waiting request and says nothing was sent.
* A yes more than one turn later, or for a different number, does not send.
* Internal callers without a chat turn (form submissions, the saver's own tests) are unchanged.
* The confirmation is cleared when the request is saved.

## Student experience
One extra short turn before a request is sent ("Before I send this: shall the admissions team call **Kiran** on
the number ending **6789** about admissions? Reply **Yes** to send it, or tell me what to change."). The number is
shown masked, so a wrong number on file is noticed before anyone is called.

## Tests
`backend/tests/test_v419_action_consent.py` (7 tests): the model's consent alone does not send; the next-turn yes
sends exactly that request and clears the state; a yes for another number or a stale yes does not send; campus
visits need confirmation too; the confirm button sends; confirm words in English, Hindi and Telugu.
`test_v419_tool_arg_grounding.py` and the full backend suite still pass.

## Performance impact
One Redis write when asking; no extra model call.

## Rollback
Revert this PR. Waiting confirmations left in conversation state are ignored by the old code.
