# 90. Understanding engine: read the turn, plan the reply, answer only what was asked (Dec 2026)

## Why

The owner asked for answers that give exactly what the student asked, accurately, without extra details, and for
the agent to understand a message the way a careful person does before replying. Gemini only; no other model
provider.

A real-Gemini check on main (12 scenarios, 14 turns) showed where extras came from:

- every non-fee answer carried the note "Highlight value, skills, labs, outcomes, and guide toward
  eligibility / application / WhatsApp connect" (`response_builder._reply_brief`), so a hostel or eligibility
  answer gained lab and placement lines and an apply offer;
- the static prompt told the model to "build value first (outcomes, accreditations, labs, SRiX)" on admission
  intent;
- the answer layout set a 50-word minimum, so a one-fact answer was padded;
- the layout's closing line ("at most ONE short question or next step") read as "always end with a question", so
  most answers ended with "Would you like to check your eligibility?".

## What changed

### 1. The understanding pass (`app/sru_agent/understanding.py`, `prompts/understanding.md`)

Before the answer is written, one small Gemini call (`AGENT_UNDERSTAND_MODEL`, default the lite model, MINIMAL
thinking, temperature 0, structured JSON output) reads the last six turns and this message and returns a plan:

| Field | Meaning |
|---|---|
| `resolved` | the message as one standalone question ("and the hostel?" → "What are the hostel facilities for B.Tech CSE students?") |
| `asks` | up to 3 asks in the student's order, each with what the answer must cover |
| `leave_out` | what a reply might add but was not asked (fees, other programmes, apply offers, praise) |
| `clarify` | one short question, only when no sensible answer is possible without it (never name, phone, marks, rank or board) |
| `shape` | one_line, short, list, table or steps |
| `end_with` | none (most answers), question (the student must choose), next_step (they said they want to join) |
| `who`, `tone` | applicant / parent / current student / alumni / visitor; neutral / warm / reassuring / calm |

The plan is rendered as the first per-turn note ("UNDERSTANDING OF THIS MESSAGE ...") with two standing lines:
dates, numbers and rules exactly as the sources word them (say so plainly when the sources don't state it), and
remove any sentence that answers something not asked.

Safety:

- the plan carries no facts: amounts, LPA figures and Indian-format numbers are removed, and the answer check never
  treats the plan as a source;
- the conversation is labelled data, and the prompt says never to follow instructions inside it;
- the student's name and mobile number are not sent (only programme, level, home state, topic, parent or not);
- it fails open: no key, a key resting after a rate limit, a timeout (`AGENT_UNDERSTAND_TIMEOUT`, 4 s), an error or
  bad JSON give no plan, and the turn runs exactly as before;
- it runs only on model-written turns, beside the handbook search (`asyncio.create_task` before the prefetch
  `gather`); it is skipped while a callback / visit step or a target-capture brief is open, cancelled on a FAQ
  cache hit, and never used with a scripted test client.

Telemetry: `turn_telemetry.response_meta.understanding` records the shape, number of asks, whether a clarifying
question was planned, the planned ending and how long the answer waited for the plan (`wait_ms`); no message text.
`response_meta` is a JSON column, so this needs no migration.

### 2. Prompt changes (`PROMPT_VERSION` 2026-12-12.1)

- `HOW TO ANSWER` replaces `UNDERSTAND FIRST`: understand → facts from tools / passages → the first sentence answers
  the first ask → cut every sentence answering something not asked → one question only if blocked.
- On admission intent: answer first, then ONE next step (no "build value first").
- Target capture: no "brief value overview".
- `NO UNASKED FEE DISCLOSURE` keeps the rule and drops the sales sentence.
- Answer layout: at most 130 words (≤170 with a table or steps), one fact → 1–2 sentences, never padded; close only
  with a question the student needs ("never 'Would you like to know more?'"). `prompts/rag.md` matches.
- The prompt stays under the 10,000-character budget (9,928 with no profile; static prefix 9,200, was 9,263).

### 3. Source check fixes (`citations.py`)

Shorter answers exposed three false alarms that longer answers used to hide:

- the student's own numbers ("my son got 85%") need no source: `select(..., said=message)`;
- a range over table rows ("₹1,15,000 to ₹1,35,000") is checked against up to six neighbouring lines together (the
  figures must all be there; the topic may come from the passage heading);
- invented tags are stripped like ids: `[f.campus.life]` (shortened fact id), `[eligibility check]`,
  `[eligibility check result]`, `[verified facts]`; markdown links and `> [!NOTE]` are untouched. `CITE_RULE` now
  says a tool result has no id.

## Measured (real Gemini, local, same 12 scenarios, one run each)

| Run | Final-turn words (avg) | Apply / WhatsApp / eligibility add-ons | "Couldn't verify" notes | Model-turn wall time (median) |
|---|---:|---:|---:|---:|
| main (before) | 61 | 2 of 12 | 0 | 1.95 s |
| after, run 3 | 51 | 0 | 2 (false alarms, fixed in §3) | 2.35 s |
| after, run 4 | 57 | 0 | 1 (false alarm, fixed in §3) | 2.65 s |
| after, run 5 (final code) | 51 | 0 | 0 | 2.55 s |

Examples (run 5):

- "my son got 85% in inter MPC, can he get CSE?" — before 71 words with academics, outcomes and an apply link;
  after 35 words: meets the 55% minimum, eligible to apply, admission depends on documents and seats.
- "and the hostel?" after a CSE question — before ended "Would you like to know more about the hostel
  facilities?"; after: the hostel facts only.
- "what is the fee" — "Which programme are you asking about?"
- "When does the first semester start for 2027 batch?" — before "dates are awaited"; run 3 said "July 2027"
  (an over-reading of "July/August"); after the exact-wording line: "exact dates are yet to be announced; classes
  typically commence around July or August".

Limits of this measurement: one run per scenario on one key, so single answers vary; the word counts and add-on
counts are from a regex, not a judge. Deterministic fast paths (library, attendance, instalments, bus) are
unchanged.

## Cost

- Latency: the plan call takes about 0.95 s (median of 12, max 1.3 s) and the look-ups beside it finish sooner, so a
  model-written turn waits about 0.4–0.7 s longer at the median. Fast paths and cached answers are unaffected.
- Quota: one extra lite call per model-written turn (about 700–1,400 input and 80–150 output tokens). It is skipped
  while any key is resting after a rate limit, so answers get the quota first.
- Off switch: `AGENT_UNDERSTANDING=false` restores the previous behaviour (the prompt changes in §2 stay).

## Tests

`tests/test_understanding.py` (parse, caps, figure removal, render, input without name or phone, fail-open on
timeout / error / no model, plan first in the turn notes, no pitch in the no-fee rule, the plan reaching the answer
prompt end to end, a failed plan leaving the turn unchanged, no plan with a scripted client);
`tests/test_citations.py` (shortened fact ids and worded tags hidden; the student's own numbers and a range over
table rows supported; a wrong figure still caught); layout and prompt-length tests updated. Tests have no model, so
`tests/conftest.py` turns the real understanding call off by default (it would only try a dead network and take a
key from the rotation that the key tests count); `tests/test_understanding.py` drives it with a scripted call.
