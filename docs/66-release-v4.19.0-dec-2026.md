# SRU Buddy Release v4.19.0 (2 Dec 2026)

**Version**: `4.19.0` (graduated from `4.19.0-beta.1`)  
**Branch merged into `main`**: `fix/context-level-reset-and-relevance`  
**Tag**: `v4.19.0`  
**Active Prompt Version**: `2026-12-03.1`  

## Version Files Updated

- `frontend/src/version.ts` (`APP_VERSION = "4.19.0"`, `IS_BETA = false`, `APP_VERSION_LABEL = "v4.19.0"`)
- `frontend/src/components/ConversationList.tsx` (guards sidebar `"BETA"` badge with `IS_BETA`)
- `frontend/package.json` & `frontend/package-lock.json` (`"version": "4.19.0"`)
- `backend/app/main.py` (`FastAPI(..., version="4.19.0")`)

## Complete Release Highlights (v4.19.0)

### 1. Context Scope Isolation, Level Reset & Widget Reliability ([docs/60](60-context-level-reset-and-widget-audit-dec-2026.md))
- Added `fees.program_level` and `fees.said_study_level` (`ug` / `pg`) plus `_sync_conversation_scope` in `agent.py` to prevent stale `B.Tech CSE` / 10+2 marks from bleeding into PG sessions and vice versa.
- Fixed `fee_journey._after_scholarship` `NameError` (`_set_program`), finite/range academic mark validation (`fees.py`), and `"crack"` prompt-pattern scoping (`intents.py`).
- Upgraded `frontend/public/widget.js`, `ChatPage.tsx`, and `MessageBubble.tsx` with `sru-buddy:ready` / `sru-buddy:ping` handshake queue, Escape-to-close modal/widget handling, viewport height/resize scroll restoration, empty `data-label` tooltip suppression, and `test-widget.mjs` tests.

### 2. Consultative Admission Conversion & Target Capture ([docs/61](61-admission-hint-conversion-dec-2026.md))
- Converts subtle career, field, budget, home-state, family, sports, and low-score hints strictly to matching UG/PG SRU pathways without unrelated course dumps or silent `B.Tech CSE` fallbacks.
- Added target admission capture (`_is_target_capture_turn()`, `build_target_capture_brief()`) surfacing official admissions links (`https://admission.sru.edu.in/`, WhatsApp `wa.me`, helpline) and value highlights before stepping into verified eligibility checking.
- Expanded citation marker stripping (`citations.py`) to strip internal `[fact.*]` tags alongside `[Pxxxx]` markers.

### 3. Defender of SR University Advocacy ([docs/62](62-defender-of-sru-dec-2026.md))
- Enforced `TRUST RULES #4` (`DEFENDER OF SR UNIVERSITY`) in `prompt.py`, `AGENTS.md`, and `docs/14-ai-behavior.md`: responds to fee-comparison, location, age, and rival comparison objections with net scholarship affordability (`10%–40%` + `20` concessions) and verified institutional distinctions without apologetic openings or attacking competitors, while keeping fixed policy/factual answers accurate.
- Expanded multi-pillar retrieval (`fact_service.py`), objection-defense briefs (`response_builder.py`), and positive brand advocacy guardrails (`guardrail_service.py`).

### 4. Human Admissions Closer & Official Portal Normalization ([docs/63](63-human-closer-no-unasked-fees-dec-2026.md), PR #75)
- Enforced strict no-unasked-fee discipline across `tools.py`, `card_service.py`, `quick_facts.py`, `response_builder.py`, `followups.py`, and `agent.py` so tuition figures appear only when requested.
- Unified admissions links across codebase and handbook to `https://admission.sru.edu.in/` (PR #75 + `d2c602b`) and fixed `sanitizeNumbers.ts` / `guardrail_service.py` `wa.me` link formatting.
- Kept interactive `AgentContactLinksCard` actions (Apply Online, Chat on WhatsApp, Call Admissions, Email) visible in `mode="admissions"` on `Cards.tsx`.

### 5. Dynamic Programme & Specialisation Comparisons ([docs/64](64-dynamic-programme-comparisons-dec-2026.md))
- Added `backend/app/sru_agent/comparisons.py` (`extract_targets`, `resolve_target`, `comparison_profile`, `build_comparison_card`) grounded in curriculum, labs, and fee circular data.
- Fixed `card_service.py` and `fees.compare_programs()` so comparison queries compare strictly the asked programmes/specialisations (no unrelated Core CSE substitution or unrequested fee leakage).

### 6. Multilingual Turn Matching & Unasked Fee Leak Guards ([docs/65](65-multilingual-and-no-unasked-fee-guard-dec-2026.md))
- Added `classify_turn_language()`, `detect_language_hint()`, and `has_language_mismatch()` in `response_builder.py`, dropped stale `"language"` from `_prompt_profile()`, enforced respectful honorifics across Telugu/Tenglish (`meeru`/`meeku`/`mee`), Hindi/Hinglish (`aap`/`aapka`), and regional languages, and added pre-flush stream buffering + automatic single-pass language-drift recovery in `agent.py` (`PROMPT_VERSION = "2026-12-03.1"`).
- Expanded `_EXPLICIT_FEE_ASK` with regional Telugu/Hindi fee keywords, filtered raw tuition fee passages in `handbook_context.py`, and enforced streaming + final `strip_unasked_fee_mentions()` checks in `agent.py` & `guardrail_service.py`.

### 7. CI & Platform Baseline Integrated from `main` (PR #72, #73, #75)
- Integrated CI Playwright install retry (`frontend/scripts/install-playwright-browser.sh`, `.github/workflows/ci.yml`), official admission link regression test (`backend/tests/test_admission_link.py`), and the 12 audit/platform fixes from PR #72 (`v4.19.0-beta.1`).
