# Multilingual Turn Matching & Unasked Fee Leak Guard (Dec 2026)

**Prompt Version**: `2026-12-02.6`

## Problem Solved

1. **Cross-turn Language Drift**: When a conversation started in English (`"hi"`) and the student switched to Romanized Telugu/Tenglish (`"naku cse aiml gurunchi chepu"`), `_reply_brief()` previously returned `None` on exact-course queries, while prior English turns and saved `profile["language"] == "english"` pulled the model into answering in English.
2. **Unasked Tuition Fee Leaks**: Non-fee programme queries could retrieve raw fee-table handbook passages (such as tuition fee structures) or echo tuition figures from document/history context even though the student never asked about fees.

## Implemented Architecture

- **Dynamic Per-Turn Language Hint (`backend/app/sru_agent/response_builder.py`)**:
  - Added `detect_language_hint(message)` to detect Telugu script, Devanagari Hindi, other non-Latin scripts, Romanized Tenglish, Romanized Hinglish, and English without hardcoding topics or answers.
  - Updated `_reply_brief(...)` to inject `detect_language_hint(message)` per turn, alongside `NO UNASKED FEE DISCLOSURE (MANDATORY)` whenever the student has not explicitly asked about fees.
- **Latest-Turn Language Priority (`backend/app/sru_agent/prompt.py`, `backend/app/sru_agent/agent.py`)**:
  - Bumped `PROMPT_VERSION = "2026-12-02.6"` and instructed the model to match the student's latest message language and script even when earlier turns used a different language.
  - Dropped stale `"language"` from `_prompt_profile()` in `agent.py` so earlier English turns do not override the current turn's language.
- **Retrieval-Stage & Streaming/Final Fee Guards**:
  - Expanded `_EXPLICIT_FEE_ASK` in `backend/app/sru_agent/tools.py` with regional Telugu/Hindi fee vocabulary (`karchu`, `kharch`, `ఫీజు`, `ఫీసు`, `శుల్కం`, `शुल्क`, `फीस`, `फ़ीस`).
  - Added `_is_fee_schedule_passage()` and `_filter_fee_passages()` in `backend/app/sru_agent/handbook_context.py` for both `_handbook_context()` and `_hybrid_handbook_context()` to suppress raw tuition/semester fee table passages unless `_EXPLICIT_FEE_ASK` matches.
  - Added `strip_unasked_fee_mentions(text)` in `backend/app/services/guardrail_service.py` to remove unasked tuition/semester/annual rupee sentences while preserving placement figures (e.g., `₹51 LPA`, `₹76+ Cr`) and special fee concessions.
  - Expanded `_SENSITIVE_DETAIL` in `backend/app/sru_agent/agent.py` to buffer potential tuition/semester fee mentions while streaming, filtered unasked fee segments via `_has_unasked_fee_block`, and ran `strip_unasked_fee_mentions(final)` at finalization unless fee disclosure was explicitly requested or a fee tool/card ran.

## Verification Scope

- Updated `PROMPT_VERSION` assertions in `backend/tests/test_admission_hint_conversion.py`, `backend/tests/test_response_length_and_scannability.py`, and `backend/tests/test_security_ai.py`.
- Added multilingual Tenglish/Hinglish/Telugu and unasked-fee guard tests in `backend/tests/test_admission_hint_conversion.py`.
