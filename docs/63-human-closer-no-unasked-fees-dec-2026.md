# 63 — Human Admissions Closer: No Unasked Fees & Interactive WhatsApp/Apply Cards (2 Dec 2026)

## Goal
Adopt the practical discipline of a seasoned human admissions closer at SR University: never volunteer or expose headline rupee fees unless a student explicitly asks about fees/tuition/cost, lead with programme value, career outcomes, and actionable conversion channels (interactive Apply Online + WhatsApp Connect + Call Admissions buttons), and move students naturally into eligibility checking and counselling.

## Changes
- **Zero Unasked Fee Disclosure** ([tools.py](file:///d:/University-AI-main/backend/app/sru_agent/tools.py), [card_service.py](file:///d:/University-AI-main/backend/app/services/card_service.py), [quick_facts.py](file:///d:/University-AI-main/backend/app/sru_agent/quick_facts.py), [response_builder.py](file:///d:/University-AI-main/backend/app/sru_agent/response_builder.py), [followups.py](file:///d:/University-AI-main/backend/app/sru_agent/followups.py), [agent.py](file:///d:/University-AI-main/backend/app/sru_agent/agent.py)):
  - Added `_strip_unasked_fees()` in `tools.py` for `tool_get_program_info()` and `tool_list_programs()`: when the student message did not ask for fees/cost/tuition/scholarships, raw tuition figures are withheld while preserving full tool payloads when fees are asked (or in empty-context unit tests).
  - Removed `is_cse_join_query` from `is_cse_fee_query` in `card_service.py` so joining intent on B.Tech CSE never triggers an unsolicited `fee_breakdown` card.
  - Updated `quick_facts._robotics()` and `_design_interest()` to omit unrequested tuition lines via `_programme_line(..., include_fee=False)`.
  - Updated `build_target_capture_brief(..., include_fees=False)`, `agent._small_talk_chips()`, `target_chips`, and non-fee `followups.py` chip sets (`programs`, `eligibility`, `interest_hint`, `default`) to avoid pushing `"fees"` until asked.
- **Interactive WhatsApp Connect & Apply Online Action Cards** ([Cards.tsx](file:///d:/University-AI-main/frontend/src/components/Cards.tsx), [tools.py](file:///d:/University-AI-main/backend/app/sru_agent/tools.py), [agent.py](file:///d:/University-AI-main/backend/app/sru_agent/agent.py)):
  - Updated `AgentContactLinksCard` in `Cards.tsx` so `mode="admissions"` keeps the full Apply Online + Chat on WhatsApp + Call Admissions + Email buttons visible (instead of switching to `VisitContactCard`), personalises the header with `target_program` when set, and shows `visit_phone` as a secondary helpline line.
  - Attached the `get_contact_and_apply_links` action card cleanly on both general joining intent and target-programme capture turns in `agent.py` (only after a successful response, keeping rate-limit/error states clean).
- **Prompt Closer Discipline** ([prompt.py](file:///d:/University-AI-main/backend/app/sru_agent/prompt.py), `PROMPT_VERSION = "2026-12-02.4"`):
  - Added explicit `NO UNASKED FEE DISCLOSURE` and `HUMAN ADMISSIONS CLOSER` guidelines under `CONSULTATIVE ADMISSION CONVERSION`.

## Verification
- Extended [test_admission_hint_conversion.py](file:///d:/University-AI-main/backend/tests/test_admission_hint_conversion.py) with `test_no_unasked_fees_are_leaked_across_tools_cards_or_quick_facts` and interactive admissions card / chip checks; updated `PROMPT_VERSION` checks in [test_security_ai.py](file:///d:/University-AI-main/backend/tests/test_security_ai.py) and [test_response_length_and_scannability.py](file:///d:/University-AI-main/backend/tests/test_response_length_and_scannability.py).
