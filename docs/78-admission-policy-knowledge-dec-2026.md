# 78. Admission policy knowledge: entrance test, management quota, lateral entry, refund, transport (Dec 2026)

Fixes P0-1 to P0-4 and part of P0-5 from the beta audit (docs/77): the testers' handwritten issues 5.1 to 5.7.

## What was wrong

| Question (paraphrased) | Beta answer | Cause |
|---|---|---|
| Is there an entrance test? | named an "SRU entrance test" and an exam found in no source | no admission-route fact; retrieval sent rankings and packages instead |
| Is there a management quota? | "no separate management quota seats" | same; the fact sat only in a handbook bullet |
| Can I get admission without ECET? | "Yes, you can! B.Tech Lateral Entry…" | keyword fast path with fixed text |
| Refund if I cancel? | "not listed" plus a disclaimer | no fact |
| Bus fee? | tuition card (Nov); later the admissions number as the "transport office"; "about ₹30,000 (varies by distance)" | no transport fact; wording written in code |
| Admissions email? | the whole contact block; two different emails across the chat | one answer for every contact question |
| Counsellor timings? | written by the model | only "office timings" reached the settings-based answer |

## What changed

1. **Five facts in `knowledge_base/verified_facts.json`** (version 2027-28.3), each with source, status, validity,
   tags, an aspect and `needs_admin_confirmation`:
   - `fact.admissions.routes_and_entrance` (verified): regular UG admission, including the management quota, is
     on 10+2 marks and seat availability with no separate SRU entrance exam; EAPCET / JEE / board / IB results set
     the scholarship slab; Ph.D. and lateral entry have their own rules.
   - `fact.admissions.management_quota` (verified): offered; no fee, donation or seat count is stated.
   - `fact.admissions.lateral_entry` (university-reported): diploma holders join year 2, 3 years / 6 semesters;
     ECET required (the university's admissions team); ₹15,000 a year lateral concession from the circular.
   - `fact.admissions.refund_on_cancellation` (university-reported): no refund on cancelling admission under the
     university's admission policy; confirm the case with the Admissions Office; regulatory refunds are handled by
     that office.
   - `fact.campus.transport` (verified): routes, timings (with the 5:00 / 5:40 PM conflict stated), ₹30,000 a year
     from the circular, no route-wise charges published, no mid-year refund, transport email.
2. **Retrieval (`fact_service.retrieve`)**: new aspects `admission_routes` and `transport`; a question naming no
   aspect gets the highlights only when it is broad ("why SRU?", "about SRU", or `broad=True` from the agent for
   the why/about intents); otherwise only facts whose tags it matches, or none. For admission routes and transport
   only the rule asked about is returned. The tag "the" counts as the THE ranking only when written "THE".
3. **Fast answers (`quick_facts`)**: lateral entry is built from its fact and never confirms admission without ECET;
   the bus answer names the transport office email and says the circular has no route-wise charges; a question
   for one contact detail (email, phone, WhatsApp, address, hours) gets only that detail; counsellor hours
   ("counsellor timings", "when are counsellors available") always come from the admin settings.
4. **Wording**: the fee steps' bus question quotes the circular ("₹30,000 a year on the fee circular"), not
   "varies by distance"; the sports answer no longer calls volleyball, kabaddi, table tennis or chess "not listed"
   (handbook 01 lists them).

## Not changed here

- The admissions email: the config uses `info@sru.edu.in`; handbook 09 also lists `admissions@sru.edu.in`. Needs a
  decision (docs/77 §6).
- Prompt rule 4 ("Defender of SR University"), `normalize_positive_brand_advocacy` and the placement fact's source
  label: next change (P0-5, P0-6).

## Tests

`backend/tests/test_admission_policy_knowledge_dec2026.py` (synthetic details only): the facts and their amounts
against the fee circular; each policy question retrieves only its own fact; abuse, reactions and "tell me a joke"
retrieve nothing; broad questions still get the highlights; lateral entry without ECET is never confirmed; the bus,
one-detail contact and settings-based hours answers; handbook sports; the model's prompt for management quota,
entrance and refund questions holds that fact and no ranking or placement fact.
