---
name: sru-admissions-policy
description: Fees, concessions, scholarships and eligibility rules for SRU Buddy. Use before touching fee or eligibility code, fee cards, or answers that mention money or admission criteria.
---

# Admissions policy rules

- One fee source: `backend/app/sru_agent/fee_policy_2027_28.json` (the 2027-28 fee circular), read through
  `fees.py`, `fee_plan.py` and the semester engine. No amounts anywhere else: not in prompts, handbook text or the
  frontend. The frontend calculator is checked by `frontend/scripts/test-fee-calculator.mjs` (3,794 cases).
- Eligibility: `eligibility.py` is the single engine. Marks are out of the board's maximum (for example 1000);
  impossible values are rejected and asked again.
- The model explains; code computes. Any rupee amount in a reply must equal the calculator's output.
- Scholarship or fee tools run only with marks and programme the student actually gave (never a guessed 94%).
- Ranking and comparison questions follow AGENTS.md rule 22: lead with SR University's verified distinctions from the
  handbook, never invented ones, and never open with a blunt negative.
- Keep the disclaimer: "SRU Buddy is an AI assistant and can make mistakes. Please verify important details." (since 1 Dec 2026)
