---
name: sru-memory-state
description: Student profile, conversation state, continue/start-fresh, edit and reply in SRU Buddy. Use when changing backend/app/sru_agent/memory.py, journey state or anything that remembers what a student said.
---

# Memory and conversation state

- Profile per session (`memory.get_profile` / `update_profile`): name, phone, programme interest, marks, parent flag.
  Stored in Redis with PostgreSQL `user_memories` as the durable copy.
- Conversation state per conversation (`memory.update_conversation_state`): active programme, fee intake, pending
  action, dialogue, gate state. Saved in chunks (`cstate.<id>#n`).
- Turn snapshots allow "edit my last message" (`memory.get_turn_snapshot` / `restore_turn_snapshot`).
- Returning students choose continue or start fresh; start fresh gets a new session id and a full reset.

Rules:
- Never ask again for something the student already gave; offer "use or change" instead.
- The latest value the student gives wins (marks corrections recalculate).
- A tool argument may only come from the student's messages or saved profile, never from the model's guess.
- Student data is private: never in logs, telemetry text, eval datasets or shared screenshots without masking.
  Phone numbers and names in evals must be synthetic.
