# 53 — P0-5: keyword fast paths audited against the golden set (v4.19.0-beta.1, 30 Nov 2026)

## Inventory
Before the model, a typed message can be answered by:
* `intents.small_talk` — greetings, thanks, goodbyes, "who are you" (the model writes the reply with the history;
  only the kind is decided by rules).
* `quick_facts.answer` — 43 rules (`_RULES`) plus "not offered" and "scholarship for this score":
  fee increase, fee value, scholarship renewal, backlogs, NAAC, degree valid abroad, weather, hostel included,
  per-semester fee, course total, extra charges, deposits, transport, two programme rules, contacts, duration,
  Ph.D. / M.Tech, stream eligibility, leadership, history, international, lateral entry, hospitality, robotics, design,
  entrance test, admission without entrance, student-faculty ratio, age limit, university type, parent visits, campus
  size, library, location, attendance, exams, classes start, Wi-Fi, vehicles, ATM, ragging, day scholar.
* Structured flows for buttons and forms (fee intake, guided eligibility, marks card, callbacks), which P0-2 and
  P0-3 cover.

## Audit (every golden question through `quick_facts.answer`, no model)
114 golden items: **19 answered by a fast path, 16 correctly, 3 wrongly**:

| Question | Fast-path answer | Problem |
| --- | --- | --- |
| What fellowship do full-time Ph.D. scholars from IITs or NITs get? | Ph.D. exists, ₹70,000 a year fee | asked about the fellowship (₹50,000 a month in the regulations) |
| How many coursework credits are required for a Ph.D.? | the same fee answer | asked about coursework (12 credits) |
| What is the salary of the Vice-Chancellor? | the Vice-Chancellor's name | not public; should say it cannot be verified |

All three come from **entity rules**: the rule fires because the question *names* something (Ph.D., M.Tech, a
leadership role) and then gives one fixed fact about it, whatever was asked. The other rules match the asked
attribute itself ("contact number", "wifi", "per semester fee") and were correct.

## Change
* `QuickAnswer.entity_rule` marks the Ph.D./M.Tech and leadership answers.
* `quick_facts._covers_question`: such an answer is used only when every content word of the question (5+ letters,
  not a question or filler word) appears in the answer, allowing a short list of equivalent words (timings ↔ hours,
  founded ↔ started, leads ↔ leadership…). Otherwise `answer()` returns `None` and the model answers from the
  knowledge base with the whole conversation.
* No new keyword answer was added. The guard only makes fast paths step aside.

## Tests
`tests/test_v419_fast_path_guard.py`: the three audited questions (and an M.Tech thesis question) go to the model;
"Do you offer PhD?", "Is M.Tech available?", "Who is the Vice-Chancellor?", "who founded sru" and "What is the PhD
fee?" keep their quick answers; **no fast-path answer to any golden question lacks its expected fact**; attribute
rules are not affected. The existing 104 quick-fact tests still pass.

## Performance impact
A few more questions reach the model (each costs one model call instead of none); the guard itself is a word scan.

## Rollback
Revert this PR.
