# 61 — Consultative Admission Hint Conversion & Strict Relevance (2 Dec 2026)

## Goal
Ensure even subtle (~1%) admission hints (career/field interest, non-listed adjacent disciplines, budget/home-state/family/sports cues, low-score worries, or parent safety concerns) are converted naturally into actionable SR University admissions next steps—while staying 100% relevant to what the student hinted and never introducing unrelated courses (such as silent `B.Tech CSE` defaults or full-catalogue dumps).

## Changes
- **Prompt & Conversational Strategy** ([prompt.py](file:///d:/University-AI-main/backend/app/sru_agent/prompt.py), `PROMPT_VERSION = "2026-12-02.1"`):
  - Refined `SCOPE` so pure off-topic tutoring/homework/weather remain declined cleanly in one friendly line, while any subtle study, career, budget, comparison, or parent concern engages strictly with matching SRU pathways and support.
  - Replaced the generic course default (`B.Tech, MBA, BBA, B.Sc Agriculture`) with strict hint matching (`NEVER ASSUME OR DUMP UNRELATED COURSES`) and added `CONSULTATIVE ADMISSION CONVERSION (RELEVANT ONLY, GEMINI STYLE)` (no guarantees or `"best for you"`, tailored verified fit + one concrete next step via `start_guided_check`, `check_eligibility`, `get_special_concessions`, `calculate_fee`, `request_counsellor_callback`, or `https://apply.sru.edu.in`).
- **Turn-Level Subtle Hint Cues** ([response_builder.py](file:///d:/University-AI-main/backend/app/sru_agent/response_builder.py), [agent.py](file:///d:/University-AI-main/backend/app/sru_agent/agent.py)):
  - Added `_admission_hint_note()` inside `_reply_brief()` to give Gemini a compact, level-locked (`UG` vs `PG`) hint cue for bio/healthcare, computing/AI, design, business/commerce, core/hardware engineering, low-score worries, budget/concession backgrounds, and parent/safety concerns.
  - Updated `_SMALL_TALK_BRIEFS` and added `_small_talk_chips()` in `agent.py` so greetings/thanks move admissions forward and follow the active programme or `PG` level instead of serving a fixed `B.Tech CSE fees` chip.
- **Tool Selection & Concession Coverage** ([tools.py](file:///d:/University-AI-main/backend/app/sru_agent/tools.py)):
  - Expanded `_RE_CONCESSION` for implicit cues (home state/city, army/police/NCC/sports/girl-child/sibling/lateral-entry/affordability) and added `_RE_DOMAIN_HINT` to expose `list_programs` alongside `start_guided_check` and `request_counsellor_callback` within the 4-tool budget.
- **Targeted Quick-Fact Pivots & Relevant Chips** ([quick_facts.py](file:///d:/University-AI-main/backend/app/sru_agent/quick_facts.py), [followups.py](file:///d:/University-AI-main/backend/app/sru_agent/followups.py)):
  - Upgraded `quick_facts._not_offered()` to pivot directly to relevant SRU alternatives (e.g. MBBS/Pharmacy/Nursing → `B.Tech Biotechnology with AI`, `B.Tech Applied Chemistry (Drug Discovery)`, `B.Tech Food Technology`, `B.Sc Agriculture`; Architecture → `B.Des` & `B.Tech Civil`) rather than dumping the full programme list.
  - Removed the unrequested `B.Tech CSE` tuition example from `_scholarship_for_score()`.
  - Added `affordability`, `parent_concern`, and `interest_hint` topics plus `_domain_hint_chips()` in `followups.py`, eliminating silent `B.Tech CSE` chip fallbacks when no programme has been selected.

## Verification
- Added [test_admission_hint_conversion.py](file:///d:/University-AI-main/backend/tests/test_admission_hint_conversion.py) covering prompt contracts, level-locked `_reply_brief` cues, tool selection (`<= 4` tools), targeted `_not_offered` pivots, score scholarship replies without `B.Tech CSE` injection, and domain/PG/parent follow-up and small-talk chips.
- Updated `PROMPT_VERSION` assertions in [test_security_ai.py](file:///d:/University-AI-main/backend/tests/test_security_ai.py) and [test_response_length_and_scannability.py](file:///d:/University-AI-main/backend/tests/test_response_length_and_scannability.py).
