# 60 — Systemic Context Scope & Level Reset + Code Audit Fixes (1 Dec 2026)

## 1. Systemic Study-Level & Topic Context Scoping
Previously, switching study level or topic without naming a specific programme (for example, sharing Intermediate marks for B.Tech CSE, asking about PG, then saying `"continue to pg"`) continued feeding `B.Tech CSE` and 10+2 board/marks context across:
- `agent.py` (`_sync_conversation_scope`, `_conversation_note`, `_prompt_profile`, `_sync_marks`, `_with_resume_chip`, `focus_program`)
- `fee_intake.py` (`_decide`), `fee_journey.py` (`_decide`, `resume_chip`), `dialogue.py` (`_decide`, `_broad_fee`, `_ask_program`)
- `tools.py` (`tool_calculate_fee`, `tool_check_eligibility`, `tool_get_program_info`, `tool_list_programs`, `select_tools_for_message`)
- `handbook_context.py` (`_contextual_query`), `followups.py` (`_TOPICS`, `_chips`, `suggest`), and `quick_facts.py`

Fixes implemented:
1. Added `fees.program_level` and `fees.said_study_level` (`ug` / `pg`) as the single source of truth for study-level detection.
2. Added `_sync_conversation_scope` in `agent.py` to keep `active_level`, `active_program`, `profile["program_interest"]`, `fee_eval`, `fee_intake`, `dialogue`, `last_fee_args`, `last_tools`, and `active_topic` coherent whenever a student switches study level (`ug` ↔ `pg`) or uses explicit transition phrasing (`"continue to ..."`, `"switch to ..."`).
3. Scoped `_prompt_profile` and `_conversation_note` so 10+2/UG academic details (`board`, `raw_marks`, `percent`, `stream`, `EAPCET`, `JEE`) are kept in DB storage for future UG reuse but never injected into PG prompts or eligibility checks (and vice versa for `degree_percent`).
4. Prevented tool fallbacks (`calculate_fee`, `check_eligibility`, `get_program_info`), `handbook_context`, `followups`, `fee_intake`, `fee_journey`, `dialogue`, and `quick_facts` from falling back to an incompatible-level programme or `"B.Tech CSE"` default.

## 2. Verified Bug Fixes (Audit Findings)
| # | Where | Fix |
|---|---|---|
| 1 | `backend/app/sru_agent/fee_journey.py` | Fixed `set_program(...)` `NameError` in `_after_scholarship` to call `_set_program(st, target_prog)` (and start fresh across UG/PG level switches). |
| 2 | `frontend/public/widget.js` | Skipped creating `.tooltip` when `data-label=""` is empty instead of rendering `"Ask SRU Buddy"`. |
| 3 | `frontend/public/widget.js`, `frontend/src/pages/ChatPage.tsx` | Replaced the fixed 350ms `sru-buddy:register` timer with a verified `sru-buddy:ready` / `sru-buddy:ping` handshake and `pendingRegister` queue. |
| 4 | `frontend/src/pages/ChatPage.tsx`, `frontend/src/components/MessageBubble.tsx` | Added Escape key handling inside widget mode to close open modals/edits first, then close the embedded widget via `closeWidget()`. |
| 5 | `frontend/public/widget.js` | Added `clearPanelVV()`, `window.addEventListener("resize", ...)`, and mobile scroll lock/restore so inline `height`/`top` and `overflow` are cleanly reset on desktop resize or close; added `e.source === frame.contentWindow` verification, ES5 `catch` blocks, and mounting onto `documentElement` to avoid transformed-`<body>` clipping. |
| 6 | `backend/app/sru_agent/fees.py` | Added finite and range bounds validation (`percent` 0–100, `jee_percentile` 0–100, `ib_score` 0–45, `eapcet_rank` ≥ 1) across `calculate_fee`, `check_eligibility`, and `scholarship_for`. |
| 7 | `backend/app/sru_agent/intents.py` | Scoped `"crack"` in `_ADVERSARIAL_PROMPT_PATTERN` to security assets / `"crack into"` so legitimate queries like `"How do I crack JEE for the admission system?"` are never falsely blocked. |

Note on CSP / YouTube finding: `Cards.tsx` renders YouTube recommendations as external thumbnail links (`target="_blank"`), not embedded `<iframe>` players, so `frontend/vercel.json` CSP (`default-src 'self'`) did not block YouTube cards and needed no relaxation.

## 3. Regression Tests Added
- `backend/tests/test_context_level_reset.py`
- `frontend/scripts/test-widget.mjs`
