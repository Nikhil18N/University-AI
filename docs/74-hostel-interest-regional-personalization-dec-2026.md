# 74. Hostel interest and regional personalization (Dec 2026)

When a student (or a parent) says they plan to live in the SRU hostel, SRU Buddy answers their question first, then
asks once for their home state in a small boxed form, and shows a "Your Home Away From Home" card with a welcome
written for them. The student's home state and hostel interest are kept in their profile, put on their lead, and
counted in a new admin section, "Hostel Interest & Regional Insights".

## How a turn works

1. The agent answers the message as before (fast paths, model, tools). Nothing is asked before the answer.
2. `run_agent` then calls `hostel.after_turn` (`backend/app/sru_agent/hostel.py`):
   * a home state the student states about themselves in this message ("I'm from Kerala", "main Bihar se hoon") is
     saved (`home_states.find_in_text`; a state only mentioned, or the state of an exam or board, is not);
   * the student's messages in this conversation are read for hostel interest (`hostel_interest.assess`), merged
     with the model's own reading if it called `note_hostel_interest` (`hostel_interest.combine`);
   * a confirmed interest sets `hostel_interested` and `hostel_interest_at`; a later explicit "no" clears
     `hostel_interested` (the time of the first interest stays);
   * `hostel_interest.decide` picks at most one card: the **home state form** (confirmed, no state yet, not shown in
     this conversation, never after "Maybe later") or the **Home Away card** (confirmed and the state is known; once
     per state, so a corrected state shows it again).
3. The card is sent as a `card` event and added to the `done` event's `cards`, so a reopened chat shows it too.

### Interest levels

| Level | Examples | What happens |
| --- | --- | --- |
| exploration | "Does SRU have a hostel?", hostel fee, AC rooms, food, "I want to know the hostel fees" | answer only |
| consideration | "thinking about the hostel", "should I take the hostel?", "how do I book a room?" | answer only |
| confirmed | "I am planning to stay in the hostel", "I want to book a hostel room", "admission along with hostel accommodation", "I have decided to join the hostel", "my son will stay in the hostel", "hostel lo untanu", "hostel me rahunga" | answer, then form or card |
| not_interested | "I don't want to join the hostel", "hostel nahi chahiye", "I'll be a day scholar" | nothing; clears an earlier interest |

The text is read clause by clause: a negation only affects its clause ("hostel, but not AC" is still a plan), a
question is never a decision, a parent speaking for their child counts, and "I'll stay there" is read with the hostel
talk in the previous two messages. The latest explicit "no" wins; otherwise the strongest level reached stays (a fee
question after deciding does not undo the decision).

The model tool `note_hostel_interest(level, on_behalf_of_child)` is offered when the message mentions the hostel
(or day scholar). It only records the model's reading in the conversation state; code decides what follows and the
model never writes to the database.

## The home state form (`card_service.build_home_state_form`, card type `home_state_form`)

Location icon, "Let's get to know you better", "Personalized hostel assistance", the question "May I know which
state you're from? I'd love to help make your transition to SR University more comfortable.", the label "Home
state", one searchable list ("Select your state") of the 28 states and 8 union territories alphabetically and
"Outside India" last, "Continue" (disabled until a state from the list is chosen), "Maybe later", and the note "Used
to personalize your university guidance." No chips, no "Other State", no list in the chat text.

The form is sent as structured data: `home_state: {"choice": "select" | "later" | "change", "state_code": "KA"}` on
`POST /api/v1/agent/stream`. The agent checks the code against the approved list again. While the form is open, a
typed state ("telengana", "Karnataka", "I'm from Goa") or "maybe later" / "skip" / "not now" answers it the same way.

* Continue: the state is saved (`home_state`, `state_captured_at`), synced to the lead, and the Home Away card follows.
  A second Continue for the same state (double tap, resent after a refresh) answers "You're all set" with no new card.
* Maybe later: `state_form_declined` is saved and the form is never offered again (any conversation of this
  session). A state the student types later is still saved.
* Change state (on the card): the form again, with the current state selected.

Only the state is asked for: never a city, district, address or previous university.

## The Home Away card (`card_service.build_home_away_card`, card type `home_away_card`)

"Your Home Away From Home", "A new place. New friendships. A new beginning.", a symbolic journey (home state marker,
a gently animated dashed path, SR University, Warangal, Telangana; no animation with reduced motion; not a map
route), the personalised welcome, a short line for the category (out-of-state: settling in; Telangana: comfort and
convenience close to home; Outside India: welcoming, the country is never guessed), four sections and "Change state".

Each section sends a message the agent answers with its usual tools and sources (nothing is pre-written in the card):

| Section | Message sent |
| --- | --- |
| Your New Home | Tell me about the hostel rooms, accommodation types, facilities and fees |
| Comfort & Food | Tell me about the hostel mess, dining and amenities |
| Find Your Community | What clubs, events and student support are there on campus? |
| Plan Your Journey | How do I reach SR University and get ready to join the hostel? |

## The welcome

Written by the model for this student and conversation (versioned prompt `backend/prompts/home_state_welcome_v1.md`,
through `agent._model_words`, so the reply language and the conversation are respected). The prompt offers an
optional greeting word for six states (spec examples) that the model may use once; it is never required and never
implies the student's language. The text is then checked (`hostel.acceptable_welcome`): at most 55 words, one
paragraph, no question, and no numbers, fees, scholarships, bookings, distances, or words about language, religion,
food, culture, community or finances. If the model is off (admin "Answers written by the AI") or the text fails the
check, one of three varied fallbacks for the category is used (a parent gets a parent version). The home state never
changes fees, scholarships, eligibility or any service.

## Data

Profile (`user_memories`, `agent.` keys, `agent_profile_store.DURABLE_KEYS`): `home_state` (approved name),
`hostel_interested`, `hostel_interest_at`, `state_captured_at`, `state_form_declined`. Per conversation (`cstate.`):
`hostel = {level, model_level, parent, form_shown, form_open, card_shown_for}`.

`prospective_leads` (migration `m3n4o5p6q789`, idempotent):

```sql
BEGIN;
ALTER TABLE public.prospective_leads
    ADD COLUMN IF NOT EXISTS home_state VARCHAR(100),
    ADD COLUMN IF NOT EXISTS hostel_interested BOOLEAN NOT NULL DEFAULT FALSE,
    ADD COLUMN IF NOT EXISTS hostel_interest_at TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS state_captured_at TIMESTAMPTZ;
CREATE INDEX IF NOT EXISTS idx_leads_home_state ON public.prospective_leads (home_state);
CREATE INDEX IF NOT EXISTS idx_leads_hostel_interest ON public.prospective_leads (home_state)
    WHERE hostel_interested = TRUE;
COMMIT;
```

This is the SQL to run in the Supabase SQL editor if the migration is not run by the app. It changes no data and
keeps Row Level Security on the table as it is (migration `j0k1l2m3n456`); the backend still connects as the table
owner and the frontend never gets database credentials.

Lead sync (`lead_service.sync_hostel_fields`, wired through `agent_bridge.agent_hostel_syncer`): the lead saved from
this chat (`last_lead_id`) and every lead with the same mobile number (last 10 digits) get the state and interest.
No lead is created; nothing else on a lead changes; the state follows the student's latest answer; the first
interest time is kept. A student without a lead keeps the values in the profile, and `create_lead` copies them when
a lead is created (callback / visit requests from the agent pass them; `LeadCreate` accepts `home_state`,
`hostel_interested`, `hostel_interest_at`, `state_captured_at`, and refuses a state not on the list). A database
error never breaks the chat (the next change syncs again).

## Admin

* `GET /api/v1/admin/leads/hostel-insights?date_from=&date_to=` (admin key): unique hostel-interested students (one
  per mobile number; the latest state each gave), Telangana, other states / UTs, Outside India, not provided, states
  represented, completion rate, and counts by state. Dates filter on `hostel_interest_at` (else `created_at`).
* `GET /api/v1/admin/leads` and `GET /api/v1/admin/leads/export` take `home_state` (a name, `not_provided` or `all`),
  `hostel_interested`, `date_from`, `date_to` (on `created_at`); the export also takes the list's other filters. The
  CSV gains Home State, Hostel Interested, Hostel Interest At and State Captured At, and a cell that starts like a
  spreadsheet formula is prefixed with `'`.
* Admin > Leads: the "Hostel Interest & Regional Insights" section (metrics, a schematic tile map of India where a
  tile filters the leads, top states, Telangana vs out-of-state, 7 days / 30 days / all time / custom dates), refreshed
  with the leads and every minute while visible; the leads table shows home state, hostel interest and their times;
  new filters for home state, hostel interest and dates. The tile map is schematic on purpose: one equal tile per
  state, so small states stay readable and no border is drawn.

## Tests

* `backend/tests/test_hostel_personalization.py` (134 tests): the state list (all 36 + Outside India by name and
  code, abbreviations, old names, misspellings, invalid input, explicit statements vs mentions), interest levels
  (exploration, fees without interest, explicit interest, several messages, parents, negatives, multi-intent,
  Telugu / Hindi, typos), the chat (form after the answer, once per conversation, no form without a confirmed
  interest, Continue, duplicate submission, Maybe later never asked again, typed state and typed "not now" while the
  form is open, a state already given, a corrected state, Change state, an unknown code, a fresh start, parents,
  Outside India, a database failure during sync, the four actions), the welcome (fallbacks vary and pass the check,
  unsafe model text rejected, the model's text used), the model tool, the request schema, the migration, the lead
  sync, the insights counting and date filter, and the admin routes (key required, filters, CSV).
* `frontend/e2e/hostel-personalization.spec.ts`: the form and card on desktop and mobile (search, keyboard,
  Continue disabled until a valid choice, structured submission, actions, Change state), Maybe later, reduced motion.
* `frontend/e2e/admin-hostel-insights.spec.ts`: the insights section, lead columns, filters, map tile filter and CSV.

## Limitations

* The rules reader covers English and common romanized Hindi and Telugu phrases. Other languages and scripts rely on
  the model's `note_hostel_interest` reading, which needs the model to be available.
* The app has no dark-mode switch today; the new cards and the admin section use the theme variables, so they
  follow `[data-theme="dark"]` if it is turned on.
* A city alone ("I'm from Hyderabad") is not turned into a state: the student is asked instead.
