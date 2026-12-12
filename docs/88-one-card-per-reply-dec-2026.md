# 88. One small card per reply (Dec 2026)

App version 4.20.6-beta.1. Prompt version unchanged.

## What went wrong (11 Dec chat export)

A single reply could stack several cards. For example:

- a topic card, then two videos under it;
- the student's own fee card, then a generic fee table;
- a table in the reply text, then a generic table card with the same figures.

One answer filled the whole chat window, on a phone more than a screen. The student asked for "minimal, small"
replies.

## The rule

`backend/app/sru_agent/card_budget.py` decides which cards a reply shows. `response_builder._done` builds the final
event of every reply, and it applies this rule. No path can add a second card: not a fast path, not the model, not
a flow.

| Kind | Kept | Types |
| --- | --- | --- |
| Information or media | the first one only | every type not listed below (fee card, hostel, placements, campus tour, faculty, videos, comparison...) |
| Form (the next detail to fill in or pick) | the first one only | `contact_details_form`, `academic_details_form`, `counsellor_*` pickers and marks input, `programme_catalogue`, `course_selection`, `school_selection`, `home_state_form`, `home_away_card`, `get_special_concessions`, `welcome_actions` |
| Status of this turn | always | `request_counsellor_callback`, `request_campus_visit_callback`, `counsellor_connect`, `agent_plan`, `profile` |

"The first" is the right one because cards are added in order of how directly they answer the message:

1. the card of the tool the model chose for this question;
2. cards matched on keywords;
3. topic videos.

When a student asks "show me hostel videos", the video tool's card comes first and is the one kept. Topic videos
are shown only when the reply has no other information card.

A reply whose text already has a table gets no generic table card (`fee_breakdown`, `comparison`). The student's
own fee card (`calculate_fee`) is not a generic table and stays.

## Tests

`backend/tests/test_one_card_per_reply_dec2026.py` checks:

- only the first information card is kept;
- topic videos do not stack under a topic card;
- videos that were asked for are kept;
- one form is kept with the answer card;
- status cards are always kept;
- a reply with its own table gets no second table;
- `_done` applies the rule.
