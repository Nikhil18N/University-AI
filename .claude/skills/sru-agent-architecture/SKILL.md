---
name: sru-agent-architecture
description: How an SRU Buddy chat turn runs (fast paths, Gemini tool loop, tools, retrieval, answer check, streaming). Read before changing backend/app/sru_agent/, routing, tools or the model loop.
---

# SRU Buddy agent architecture

Live chat path: the frontend calls only `POST /api/v1/agent/stream` (`backend/app/sru_agent/router.py`), which runs
`agent.run_agent(...)` (`backend/app/sru_agent/agent.py`). The older `/api/v1/chat` pipeline (`services/chat_service.py`,
`prompts/system.md`) is still mounted but no frontend uses it; do not build on it.

Order inside `run_agent`:
1. Contact capture, form submissions and pending workflow state (`memory.update_conversation_state`).
2. Fast paths before the model: `intents.small_talk`, `quick_facts.answer`, fee intake / journey, dialogue, campus offers.
   These are keyword rules. They must never shadow a question about something else (see the v4.18.1 Ph.D. fix in
   `quick_facts._PG_OTHER_TOPIC`). Do NOT add new keyword answers to pass an eval: improve understanding, retrieval or
   the prompt instead.
3. Model loop (`llm_loop.py`): Gemini via `google-genai`, lite/full routing by complexity, explicit cache of the static
   prompt prefix (`prompt.build_static_prefix`), up to 4 tools offered (`tools.select_tools_for_message`).
4. Tools (`tools.py`, `tool_runner.py`): fee calculator, eligibility, scholarship, knowledge search, callback, campus visit,
   lead. Fees and eligibility are deterministic code; the model never computes money.
5. `answer_check.py` + honesty guard, then streamed text and cards. Telemetry goes to `turn_telemetry`
   (`observability.PolicyTurnTelemetry`).

Rules that apply to every change (AGENTS.md):
- The LLM stays behind the provider interface (`llm_loop`, `app/providers/`); never hardcode keys.
- Tool arguments must come from what the student said or confirmed; side-effect tools need explicit consent.
- Keep business logic out of route handlers; typed schemas in `app/schemas/`.
- The disclaimer text is fixed: "SRU Buddy is an AI assistant and can make mistakes. Please verify important details." (since 1 Dec 2026)
- Small PRs on a `feat/` or `fix/` branch; tests in `backend/tests/`; docs in `docs/`.

Run the backend tests: `cd backend && GEMINI_API_KEY=ci-dummy-gemini-key python -m pytest -q`.
