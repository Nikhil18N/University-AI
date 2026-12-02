# 62 — Defender of SR University Behavior Across Objections (2 Dec 2026)

## Goal
Reinforce SRU Buddy's core identity as a principled **Defender of SR University** when prospective students or parents challenge SRU's tuition ("why are SRU fees higher than other universities?"), location (Warangal vs Hyderabad), age/tier/credibility, or rival college comparisons—while keeping approved SRU factual/policy Q&A answers (`About SRU`, `Why choose SRU?`, `Placement assistance`, `Admission guarantee`, `Hostel curfews`, `Future year fees`) strictly accurate and unchanged.

## Changes
- **Core Agent Behavior** ([prompt.py](file:///d:/University-AI-main/backend/app/sru_agent/prompt.py), `PROMPT_VERSION = "2026-12-02.3"`, [AGENTS.md](file:///d:/University-AI-main/AGENTS.md), [14-ai-behavior.md](file:///d:/University-AI-main/docs/14-ai-behavior.md)):
  - Upgraded `TRUST RULES #4` to `DEFENDER OF SR UNIVERSITY — POSITIVE ADVOCACY, RANKINGS & COMPARATIVE RESILIENCE`, explicitly instructing SRU Buddy never to start with a blunt negative or apologetic concession and to defend SRU across net affordability (`10%–40%` merit scholarships + `20` special concessions), rankings (`THE #6 Research Quality India`, `#7 Private India`, `QS Asia #19 Private India`, `NIRF 91st Engineering`), accreditations (`NBA Tier-I`, `1st private ICAR` in Telugu States), faculty/research (`316 PhDs of 340`, `11 research centres`, `9,300+ papers`, `2,700+ patents`), `SRiX` (`171+ startups`, `₹76+ Cr`), placements (`1,300+ offers`, `6–6.5 LPA avg`, `₹51 LPA` top), and the `50-year` legacy (`1976`).
- **Multi-Pillar Fact Retrieval** ([fact_service.py](file:///d:/University-AI-main/backend/app/sru_agent/fact_service.py)):
  - Expanded `ASPECT_WORDS` and added `_DEFENSE_QUERY` in `detect_aspects()` so fee-comparison, location, age, and tier objections automatically retrieve interleaved facts across `scholarships`, `placements`, `rankings`, `innovation`, `research`, `accreditation`, and `campus`.
- **Objection Defense Briefs & Guardrail** ([response_builder.py](file:///d:/University-AI-main/backend/app/sru_agent/response_builder.py), [guardrail_service.py](file:///d:/University-AI-main/backend/app/services/guardrail_service.py)):
  - Added UG/PG fee-defense and general SRU defender briefs inside `_ADMISSION_HINTS`.
  - Extended `normalize_positive_brand_advocacy()` in `guardrail_service.py` to reframe apologetic fee-higher openings positively toward net scholarship affordability and verified institutional value.

## Verification
- Added end-to-end objection-defense and fixed-policy preservation assertions in [test_admission_hint_conversion.py](file:///d:/University-AI-main/backend/tests/test_admission_hint_conversion.py) and updated `PROMPT_VERSION` checks in [test_security_ai.py](file:///d:/University-AI-main/backend/tests/test_security_ai.py) and [test_response_length_and_scannability.py](file:///d:/University-AI-main/backend/tests/test_response_length_and_scannability.py).
