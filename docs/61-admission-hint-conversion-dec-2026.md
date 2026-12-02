# 61 — Consultative Admission Hint Conversion & Strict Relevance (2 Dec 2026)

## Goal
Ensure even subtle (~1%) admission hints (career/field interest, non-listed adjacent disciplines, budget/home-state/family/sports cues, low-score worries, or parent safety concerns) are converted naturally into actionable SR University admissions next steps—while staying 100% relevant to what the student hinted and never introducing unrelated courses (such as silent `B.Tech CSE` defaults or full-catalogue dumps).

## Changes
- **Prompt & Conversational Strategy** ([prompt.py](file:///d:/University-AI-main/backend/app/sru_agent/prompt.py), `PROMPT_VERSION = "2026-12-02.2"`):
  - Refined `SCOPE` so off-topic tutoring/homework/weather remain declined cleanly in one friendly line, while any subtle study, career, budget, comparison, or parent concern engages strictly with matching SRU pathways and support.
  - Replaced the generic course default (`B.Tech, MBA, BBA, B.Sc Agriculture`) with strict hint matching (`NEVER ASSUME OR DUMP UNRELATED COURSES`) and added `CONSULTATIVE ADMISSION CONVERSION (RELEVANT ONLY, GEMINI STYLE)` covering subtle hint conversion, **Target Admission Capture** (portal + WhatsApp + helpline first, then target brief & eligibility), and **Eligibility Progression** (post-eligibility apply/WhatsApp/callback or positive SRU alternatives).
- **Dynamic Target Admission Capture & Hint Cues** ([agent.py](file:///d:/University-AI-main/backend/app/sru_agent/agent.py), [response_builder.py](file:///d:/University-AI-main/backend/app/sru_agent/response_builder.py), [tools.py](file:///d:/University-AI-main/backend/app/sru_agent/tools.py)):
  - Added `admission_intent` / `target_channels_for` tracking and `_is_target_capture_turn()` in `agent.py` (level-agnostic, never hardcoded, skipping narrow operational/side queries like fees/hostel/placements/faculty/eligibility/specialisation-card picks).
  - Prefetches verified live contact data (`tool_get_contact_and_apply_links` with dynamic `apply_online`, `whatsapp` URL + formatted `whatsapp_number`, `phone`, `email`, `campus_visit` from `config`), `tool_get_program_info`, and optional `tool_check_eligibility` when level-appropriate marks exist; builds `build_target_capture_brief()` and registers contacts cleanly in `_source_candidates()`.
  - Added `_admission_hint_note()` inside `_reply_brief()`, enhanced `_SMALL_TALK_BRIEFS` / `_small_talk_chips()` in `agent.py`, and expanded `_RE_CONCESSION` / `_RE_DOMAIN_HINT` in `tools.py`.
- **Citation Marker Stripping** ([citations.py](file:///d:/University-AI-main/backend/app/sru_agent/citations.py)):
  - Widened `strip_markers()` and `safe_stream_cut()` to strip `[fact.*]` ids alongside `[Pxxxx]` passage ids so raw internal fact ids never appear in chat responses.
- **Targeted Quick-Fact Pivots & Relevant Chips** ([quick_facts.py](file:///d:/University-AI-main/backend/app/sru_agent/quick_facts.py), [followups.py](file:///d:/University-AI-main/backend/app/sru_agent/followups.py)):
  - Upgraded `quick_facts._not_offered()` to pivot directly to relevant SRU alternatives (e.g. MBBS/Pharmacy/Nursing → `B.Tech Biotechnology with AI`, `B.Tech Applied Chemistry (Drug Discovery)`, `B.Tech Food Technology`, `B.Sc Agriculture`; Architecture → `B.Des` & `B.Tech Civil`) rather than dumping the full programme list.
  - Removed the unrequested `B.Tech CSE` tuition example from `_scholarship_for_score()`.
  - Added `affordability`, `parent_concern`, and `interest_hint` topics plus `_domain_hint_chips()` in `followups.py`, eliminating silent `B.Tech CSE` chip fallbacks when no programme has been selected.

## Verification
- Added [test_admission_hint_conversion.py](file:///d:/University-AI-main/backend/tests/test_admission_hint_conversion.py) covering prompt contracts, level-locked `_reply_brief` cues, tool selection (`<= 4` tools), targeted `_not_offered` pivots, score scholarship replies without `B.Tech CSE` injection, and domain/PG/parent follow-up and small-talk chips.
- Updated `PROMPT_VERSION` assertions in [test_security_ai.py](file:///d:/University-AI-main/backend/tests/test_security_ai.py) and [test_response_length_and_scannability.py](file:///d:/University-AI-main/backend/tests/test_response_length_and_scannability.py).
