# 64 — Dynamic Programme & Specialisation Comparisons (2 Dec 2026)

## Goal
Make every branch/programme/specialisation comparison ("compare cse aiml and cse robotics", "ece vlsi vs eee ev", "mtech vlsi and data science", "mba vs mba agri business", etc.) genuinely compare ONLY what the student asked, using verified handbook/circular data, without substituting Core CSE or pushing unasked fees.

## Changes
- **Generic Comparison Parser & Grounded Profiles** ([comparisons.py](file:///d:/University-AI-main/backend/app/sru_agent/comparisons.py)):
  - Added `extract_targets()`, `resolve_target()`, `comparison_profile()`, and `build_comparison_card()` to parse any comparison query across UG/PG degrees and specialisations (handling compound "and" phrases like *AI and Robotics* / *Robotics and Automation* and inheriting parent degree/branch context like *mtech vlsi and data science*).
  - Supplies verified Focus, Core Subjects, Labs, Eligibility & Duration, and Career Paths grounded strictly in [06_curricula_and_course_structures.md](file:///d:/University-AI-main/backend/data/handbook/06_curricula_and_course_structures.md), [13_laboratories_and_research_centers.md](file:///d:/University-AI-main/backend/data/handbook/13_laboratories_and_research_centers.md), and [fee_policy_2027_28.json](file:///d:/University-AI-main/backend/app/sru_agent/fee_policy_2027_28.json).
- **Dynamic Comparison Cards & Tool Output** ([card_service.py](file:///d:/University-AI-main/backend/app/services/card_service.py), [fees.py](file:///d:/University-AI-main/backend/app/sru_agent/fees.py), [tools.py](file:///d:/University-AI-main/backend/app/sru_agent/tools.py), [Cards.tsx](file:///d:/University-AI-main/frontend/src/components/Cards.tsx)):
  - Removed the bug in `card_service.py` that attached the hardcoded `COMPARISON_CSE_AIML` card whenever both `"cse"` and `"aiml"` appeared; now emits `COMPARISON_CSE_AIML` only when comparing Core CSE vs CSE (AI & ML), and dynamically builds tailored comparison cards for any other valid SRU pair.
  - Updated `fees.compare_programs()` and `tools._strip_unasked_fees()` so specializations within the same fee band stay distinct and non-fee comparisons hide unasked rupee figures.
  - Updated `<ComparisonCard />` in `Cards.tsx` to display `Eligibility & Duration` alongside Focus, Career Paths, Labs, and Key Edge.
- **Comparison Prompt Scoping & Turn Isolation** ([agent.py](file:///d:/University-AI-main/backend/app/sru_agent/agent.py), [response_builder.py](file:///d:/University-AI-main/backend/app/sru_agent/response_builder.py), [followups.py](file:///d:/University-AI-main/backend/app/sru_agent/followups.py)):
  - Prevented single-programme focus locking (`_sync_conversation_scope()`, `named_prog`, `_focus_prog_name`) on comparison turns and injected grounded comparison evidence (`turn_evidence` + `STRICT PROGRAMME COMPARISON BRIEF` requesting a crisp 3-column Markdown comparison table and non-fee closing question).

## Verification
- Extended [test_admission_hint_conversion.py](file:///d:/University-AI-main/backend/tests/test_admission_hint_conversion.py) (`test_dynamic_comparisons_cover_exact_branches_without_hardcoding`) covering CSE AIML vs CSE Robotics, ECE VLSI vs EEE EV, AI & Robotics vs CSE Robotics, M.Tech VLSI vs Data Science, MBA vs MBA Agri Business, BCA vs B.Tech CSE, and negative university-comparison cases.
