# Conversation Memory

## Short-term memory
Store enough recent conversation history to resolve references and maintain continuity.

## Long-term memory
Only store explicitly permitted, useful, non-sensitive preferences or profile data.
Define retention and deletion behavior before production.

## Memory safety
- Never use memory as authorization.
- Never infer sensitive personal attributes.
- User-specific university data must come from authorized systems.
- Allow users to clear conversation history according to the product's privacy design.

## Context strategy
Use a bounded recent-message window plus optional summaries rather than sending an
unbounded conversation to the LLM.

## Smart Conversation Recovery (v4.0.0)
- Preserves conversation journey and counsellor intake state between sessions and reloads.
- Differentiates active ongoing conversations from genuine returns via strict trigger rules (page reload, fresh session, or 30+ minutes of inactivity).
- Provides personalized greetings contextually mapped to scholarship outcomes (40%, 30%, 25%, unmatched, incomplete, or general inquiry).
- Offers two explicit actions: Continue (restores exact message history and state without asking duplicate questions) or Start Fresh (resets active conversation state while isolating history and preserving verified lead identity).

### v4.8.0: when the choice appears, and what each choice does (docs/32)
- **One threshold, on the server:** `RECOVERY_RESUME_AFTER_MINUTES` (30, the value the app already used).
  `/recovery-context` measures the time since the last *message* of the most recently active conversation and
  returns `offer_choice`.
- **When the student returns:**
  - **Before the threshold** (a refresh, a short break, reopening within 30 minutes): the conversation simply
    continues. No question is asked.
  - **After the threshold:** the welcome-back panel asks whether to continue or start a new chat. Nothing is
    restored or started until the student chooses. A question typed meanwhile is answered after the choice.
  - **A tab left open:** the same choice is offered once at the end of the conversation.
- **Continue:** the saved messages are shown, and the agent reloads that conversation's history (from PostgreSQL
  when the cache has expired). It also reloads that conversation's academic details, including after a day.
- **Start a new chat** keeps the old conversation and its state intact. Its academic details are filed with it
  (offered for one-tap reuse, never applied automatically). The programme is not carried over. The student's
  name and mobile number are kept; "Not <name>?" forgets them on a shared computer.
- **Cards already shown** are remembered per conversation, so a new chat can show them again.


## Home state and hostel interest (Dec 2026, docs/74)

Profile keys `home_state`, `hostel_interested`, `hostel_interest_at`, `state_captured_at` and `state_form_declined`
are durable (kept across conversations of the session; "Start fresh" starts a new session, so it is asked again).
The conversation state keeps `hostel` (interest level, the model's reading, form shown / open, card shown for which
state). A state is saved only from the form or from the student's own explicit statement, never inferred from a
city, an exam or a board, and nothing (language, food, religion, finances) is inferred from it.

## Language preferences (Dec 2026, docs/75)

The preferred language, script and mode are durable profile keys (`agent.preferred_language`, ...); the language of
the current conversation and a temporary switch ("Explain in English") are conversation state. A fresh chat keeps
the saved preferences and starts without the previous conversation's switch; resuming a chat restores its language.
"From now on, speak in Hindi" (or the settings) updates the saved preference; "Telugu lo cheppu" changes only the
conversation. Detection writes only `last_detected_language` and never overwrites the explicit choice. Forgetting
the profile also deletes the language change events.
