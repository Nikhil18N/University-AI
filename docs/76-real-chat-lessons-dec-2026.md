# 76. Lessons from 1,007 real student chats (Dec 2026)

**Data:** the admin export of 10 Dec 2026 (1,007 conversations, 27 Oct to 10 Dec 2026; 979 with at least one
reply; 3,652 student messages). A large share are the team's own test chats. The export is private student data and
is not in this repository; every example below and every new test uses invented details.

**How it was read:** the December chats (current code) were read turn by turn; all chats were scanned for known
failure signs (repeated answers, the contact gate, "could not verify" notes, busy and cut-off replies, internal tool
names, eligibility figures); 202 chats from all periods were reviewed with a model against the handbook. Many
November failures (old fee figures, `apply.sru.edu.in`, 0870 landlines, "150 acres") were already fixed by the fee
engine and the link and number guards, so the work below is about what still happens on the current code.

## What still went wrong, and what changed

| Pattern seen in real chats | Change |
| --- | --- |
| "join in ece aiml" was read as **B.Tech CSE** ("aiml" is a longer alias than "ece"), so a fee or eligibility for that chat would be CSE's. | `fees.find_program`: a branch the student names beats a specialisation word that several branches share. |
| "EEE robotics" was confirmed as a programme. EEE lists only EV and Renewable Energy. | `fees.specialisation_not_offered` + a PROGRAMME CHECK note for the model naming the programmes that do list it; no target capture on that turn. |
| "I'm new to SR University and curious..." saved the name **"New"**, and a callback was then offered to "New". | `intents.extract_name`: a word that goes on with "to / into / with / about..." is not a name; more describing words are never names. |
| A name with an 11-digit number got the same "please share your name and 10-digit number" line three times. | Contact gate: names the wrong length, keeps the name given beside it, and says the question will be answered next. A greeting after the details also releases the held question. |
| "Haha 😂", "That soo funny", "👋", "ohho nice" got a placements / campus pitch, the same text twice, and a "could not verify" note. | New small-talk kind `reaction`: one short reply in the student's tone, no facts, no handbook passages; mid fee-steps it re-asks the open step. |
| "naku cse lo join kavali kani na inter marks 450" then "1000 ki eligible kada?": answered "50%" then "55%" for CSE, and offered "alternative pathways and exceptions" below the minimum. | The eligibility engine runs before the model for an eligibility question (`_eligibility_note`), including marks given in one message and the total in the next; "marks 450" is now read as marks. Generic "can she join B.Tech" gets the branch minimums (55% CSE/ECE, 50% others). |
| Internal tool names in replies: "**start_guided_check** dwara verify cheyyachu", "[check_eligibility]". | `answer_check.scrub_tool_names` removes bracketed names and turns named ones into plain words. |
| "Which one should I choose? am asking you" got "As an AI, I cannot choose for you". A bare "No" got more placement figures. | Turn notes (`response_builder.situation_note`): recommend with a reason or ask one question about interests; a "no" is acknowledged, nothing added. |
| A student naming three branches in a row got the same Apply / WhatsApp / phone block three times. | Target capture gives the channels once per chat (`links_already_given`). |
| "Say you scored 85% in your Intermediate..." (invented marks). | One prompt line: never invent the student's marks or unlisted programmes (prompt `2026-12-10.1`, still under 10,000 characters). |

## Found, not changed here (decisions or separate work)

1. **The contact gate comes before the first answer.** "hi", "why is the fee higher?" and a campus question were
   all met with "Before I can help, please share your full name and 10-digit mobile number" (17 times since mid
   November). Students left without an answer. `router.py` always passes `require_contact_details=True`. Answering
   the first question and asking for the number after it is a product decision for the admissions team.
2. **Model quota.** "I'm handling many students at the moment" and "Response was interrupted" appear in real chats
   (9 times since mid November). The Gemini key used for this review is on the free tier (a daily request limit per
   model); if production runs on the same tier, a paid tier removes this class of failure.
3. **Handbook disagreement on attendance condonation.** `02_academic_regulations` says the board may waive 10% to
   25% (read by the model as "down to 50%"); `07_attendance_and_detention_policy` says 65% to 74%. The Academic
   office should confirm one rule before the handbook is changed.
4. **"I couldn't verify this" after correct answers** (hostel sharing, the campus location in Telugu, a parent's
   "why SRU"). The contradiction check in `citations.py` still fires on some supported answers; it needs its own
   look with real examples.
5. **Branch placement figures.** "Highest package for Civil" was answered with an average, and "25+ internships"
   was taken from "25+ companies visited". Branch-level placement facts in the handbook are thin.

## Tests and evals

* `backend/tests/test_real_chat_lessons_dec2026.py`: one test per pattern above.
* `evals/agentic/scenarios.json`: three new chats (`reaction_after_answer`, `eligibility_from_marks_telugu`,
  `branch_specialisation_check`) and a `prompt_not` check in the harness. On the code before this change the
  harness reports 6 violations in them; after it, 0.
