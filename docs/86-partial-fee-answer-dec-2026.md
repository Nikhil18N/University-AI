# 86. A fee asked in part gets only that part (Dec 2026)

App version 4.20.4-beta.1. Prompt version unchanged (2026-12-11.4).

## What went wrong (11 Dec chat export)

A student asked "what will be the academic tuition fee" and got the whole first-year fee card: the total, the
semester-by-semester table and every other charge. The same happened for other one-part questions (a semester's fee,
the hostel charge, the bus fee). The card answered a bigger question than the one asked.

## The rule

When a fee question names exactly one part of the fee, the reply gives only that part, in one or two short lines,
and offers the full breakdown in one short question at the end. The full fee card is not shown under it.

Full fee questions are unchanged: the same fee card, in the same style.

`backend/app/sru_agent/fee_parts.py` decides this.

| Question | Part | Reply |
| --- | --- | --- |
| "what will be the academic tuition fee", "tuition fee per semester for cse" | tuition | tuition per year (and per semester if useful) |
| "1st semester fee for BBA" | semester | the amount payable in a semester |
| "hostel fee for girls ac room" | hostel | the hostel charge |
| "bus fee per year?" | bus | the bus / transport charge |
| "Application fee" | application | the application fee |
| "admission fee", "enrollment fee" | enrollment | the one-time enrolment fee |
| "exam fee" | exam | the exam fee |

A question is a whole-fee question, and keeps the fee card, when it:

- names no single part ("B.Tech CSE fees"), or more than one ("hostel and bus fee");
- asks for the whole ("total", "complete", "full", "structure", "breakdown", "4 years", "include", "along with");
- combines the programme fee with a part ("cse fee with ac hostel 4 sharing", "cse fee with bus");
- gives marks, a percentage or a rank, or asks about a scholarship or concession (the card works these out).

## How it is wired (`agent.py`)

- `fee_part = fee_parts.part_asked(message)` is worked out once per turn.
- The fee data the model gets carries `fee_parts.scope_note(part)`: answer only that amount, no first-year total,
  no semester table, no other charge, then offer the full breakdown.
- The `calculate_fee` result is not turned into a card for that turn, either from the tool loop or from the
  prefetched fee. Its tool event is sent without the result, so the chat does not draw the card either
  (`_tool_events(..., show_card=False)`).
- A one-part question does not start the scholarship evaluation steps (`_starts_fee_evaluation`).

## Tests

`backend/tests/test_partial_fee_answer_dec2026.py`: which questions count as one part and which as the whole fee;
the note the model gets; a tuition-only question gets no fee card and the model is told it was asked only for the
tuition; "B.Tech CSE fee structure" still gets the fee card.
