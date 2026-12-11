# 77. Beta audit: 1,023 chats and the testers' handwritten notes (Dec 2026)

This is the audit the "Complete Agentic Intelligence, Accuracy, Professional Behaviour & Production Readiness Upgrade"
brief asks for before any fix. It covers the 11 Dec 2026 export of student chats and the seven issues from the testers'
handwritten notes (the note images were not shared; the brief describes all seven). For each failure it records what
was asked, what went wrong, the root cause found **in the code**, and the fix or the owner of the fix.

**Privacy.** The export holds real student names and phone numbers. It was analysed only inside the session's
scratch space, was never committed, indexed or sent to an outside model, and nothing in this document identifies a
student. Examples below are paraphrased generic questions. Tests and evals use invented names and numbers.

## 1. The dataset

| | Count |
|---|---|
| Conversations | 1,023 (548 sessions), 27 Oct to 10 Dec 2026 |
| Student turns / assistant turns | 3,849 / 3,822 |
| Ratings left | 8 "Inaccurate", 5 "Helpful" |

Conversations were sorted into classes by heuristics (session shape and overlap with the repository's own test
questions), not by hand:

| Class | Conversations | How it was decided |
|---|---|---|
| Synthetic (simulations, golden questions) | 374 | non-browser session id, or mostly questions from `evals/` and `e2e/` |
| Team testing | 326 | one session with 8 or more conversations |
| Genuine or unknown | 253 | everything else with real typed questions |
| Tiles only | 51 | only Quick Start tiles were clicked |
| Empty | 13 | no student message |
| Adversarial testing | 6 | abuse or prompt-injection attempts |

Code changed during the beta, so results are reported by era of the assistant turn: **A** (to 13 Nov, 530 turns),
**B** (14 Nov to 3 Dec, 2,926 turns) and **C** (from 4 Dec, the current code, 366 turns). Every era C conversation
(34) was read turn by turn; the rest were scanned by automatic detectors.

## 2. Failures found

Counts are automatic-detector hits (all classes / genuine-or-unknown only). A detector that was checked by hand and
found to over-count says so.

| Failure | All | Genuine | Era C | Notes |
|---|---|---|---|---|
| Long answer to a short question | 129 | 65 | 1 | mostly era B; shorter answers shipped since |
| Earlier programme carried into an unrelated question | 106 | 47 | 25 | see P0-10 ("eee" in Roman Telugu read as B.Tech EEE) |
| Same answer repeated | 72 | 38 | 6 | "Here's the short version of what I mentioned above" (`agent._vary`) |
| Fee card on a non-fee question | 24 | 9 | 0 | fixed before era C |
| Reply language did not follow the student | 63 | 29 | 32 | Roman Telugu / Roman Hindi read as English and the reverse |
| Busy / error / interrupted reply | 19 | 19 | 4 | quota and the stream freeze fixed in #101 |
| "Couldn't verify" added after a confident answer | 13 | 11 | 13 | P1-2 |
| Promotion in reply to abuse, a reaction or a greeting | 24 | 7 | 16 | P0-5 |
| Off-topic question answered | 10 | 5 | 0 | |
| Callback flow the student did not ask for | 9 | 8 | 2 | includes P0-9 |
| Invalid name stored and used | 8 | 5 | 7 | "New", "RCB", "ser", a phone number, a sentence fragment; two-letter initials are not counted |
| Placement claims with no source ("audited", "on-campus drives") | 4 | 3 | 4 | P0-6 |
| Citation marker shown to the student | 3 | 2 | 3 | malformed ids such as `[Pa4253]`, tool names |
| Policy errors (entrance test, management quota, lateral entry) | 5 | 4 | 3 | P0-1 to P0-4 |
| Wrong identity ("I have no name of my own") | 1 | 1 | 1 | P0-11 |
| Counsellors "24/7" | 24 | 8 | 1 | **detector over-counted**: on review no sentence claims 24/7 counsellors; "24/7" was about security or medical help elsewhere in the reply |

## 3. The seven handwritten issues

| # | Issue | What the bot did | Root cause in code | Status |
|---|---|---|---|---|
| 5.1 | Bus fee | era B: tuition card; era C: bus amount but "the transport office confirms (admissions number)"; the fee steps said "about ₹30,000 (varies by distance)" | no transport fact; `quick_facts._transport` pointed to the admissions line; "varies by distance" written in `fee_journey.py` (the circular prints one amount) | fixed in this change |
| 5.2 | Contacts and counsellor hours | two different admissions emails in one session; hours from the model when phrased "counsellor timings" | handbook 09 lists two emails; only "office timings" reached the settings-based contacts answer | fixed (hours always from admin settings); **email needs a decision** |
| 5.3 | Entrance exam | "JEE Main, TS EAMCET, … as well as the SRU entrance test" and an exam name found in no source | no admission-route fact; for a question naming no known aspect, `fact_service.retrieve` returned the highest-priority facts (rankings, packages) | fixed: `fact.admissions.routes_and_entrance`, retrieval returns nothing when nothing matches |
| 5.4 | Management quota | "no separate management quota seats" | same retrieval fallback; the fact existed only inside a handbook bullet | fixed: `fact.admissions.management_quota` |
| 5.5 | Lateral entry | the same canned text twice, then "the short version of what I mentioned above" | keyword fast path `quick_facts._lateral` with fixed text | fixed: answer built from `fact.admissions.lateral_entry` |
| 5.6 | Refund | "not listed, confirm with Admissions" plus a disclaimer | no refund fact | fixed: `fact.admissions.refund_on_cancellation` (university-reported; **wording needs approval**) |
| 5.7 | Diploma without ECET | "Yes, you can! B.Tech Lateral Entry…" | `_lateral` matched any message with "ecet" and always said yes | fixed: never confirmed without ECET |

## 4. Root causes (verified in code, not assumed)

1. **Retrieval injected highlights into unrelated turns.** `fact_service.retrieve` treated every question naming no
   aspect as broad and returned rankings and placement facts. That is how "is there a management quota?", abuse and
   "Haha" received ₹51 LPA and THE #6. Now only a broad question ("why SRU?", "about SRU") gets the highlights;
   anything else gets the facts whose tags it matches, or none.
2. **Policy answers lived in keyword fast paths with fixed text** (`quick_facts._lateral`), not in the facts registry.
3. **The registry had no admission-route, refund or transport facts**, so the model had nothing to answer from.
4. **Promotional instructions.** The agent prompt's TRUST RULE 4 ("DEFENDER OF SR UNIVERSITY… ALWAYS champion…"),
   `guardrail_service.normalize_positive_brand_advocacy` (rewrites answers into promotion) and the placement fact's
   source label "Official Placement Audit" (no such document in the sources) produced the "audited records" and
   "on-campus drives" claims. AGENTS.md rule 22 asks for this; the new brief §17 asks for honest, neutral answers.
   Needs the rule 22 update (P0-5/P0-6, next change).
5. **No abuse or off-topic handling.** `intents.check_adversarial_guardrail` and `small_talk` return nothing for
   profanity, insults or "what does <slang> mean", so the model explains or pitches.
6. **Name extraction accepts any word** after "I'm" or as a bare message ("Hungry", "Chatgpt", "RCB", abusive words);
   #107 fixes "I'm new…". The contact form accepts a numeric name.
7. **The contact gate's own question is read as a callback request.** `agent._pending_from_history` sees "mobile
   number" in the gate message and treats the next message as a callback booking.
8. **Programme matching on substrings.** `fees.find_program("niku telugu eee …")` returns `btech_eee`.
9. **Roman Hindi detection is weak** after #105: "kaisey ho", "nmaste" and "meh hindi bola…" are read as English.
10. **The "couldn't verify" note** is appended when a cited passage is judged to contradict the answer, even when the
    answer is right (`agent.py`, `cite.get("contradicted")`).
11. **Citation markers**: `citations.strip_markers` removes `[Pxxxx]` and `[fact.*]` but not a malformed id such as
    `[Pa4253]`.

## 5. Priority inventory

| ID | Priority | Item | Change |
|---|---|---|---|
| P0-1 | P0 | Lateral entry without ECET confirmed | this change |
| P0-2 | P0 | Management quota denied | this change |
| P0-3 | P0 | Entrance test invented | this change (measure with the real model) |
| P0-4 | P0 | Refund answer | this change (wording needs approval) |
| P0-5 | P0 | Promotion in reply to abuse, reactions, greetings and unrelated questions | retrieval part in this change; prompt rule 4, `normalize_positive_brand_advocacy`, AGENTS.md rule 22: docs/79 |
| P0-6 | P0 | Unsupported placement claims ("audited", Microsoft / Amazon "on-campus") | docs/79 |
| P0-7 | P0 | Vulgar meanings explained, abuse not handled | docs/79 |
| P0-8 | P0 | Invalid names stored and used (server-side validation) | abusive first message: docs/79; the rest: next change (on top of #107) |
| P0-9 | P0 | Phone given at the contact gate turned into a callback | next change |
| P0-10 | P0 | Roman Telugu "eee" locks the chat to B.Tech EEE | next change |
| P0-11 | P0 | Identity line | docs/79 |
| P1-1 | P1 | Roman Hindi / script detection | later change |
| P1-2 | P1 | "Couldn't verify" note after correct answers | later change |
| P1-3 | P1 | Malformed citation markers | later change |
| P1-4 | P1 | Repeated answers on a repeated question | later change |
| P1-5 | P1 | Contact gate before the first answer (product decision, see docs/76) | needs a decision |
| P1-6 | P1 | English answered in Roman Tamil: the Tamil marker list contains "than" (Tamil "thaan"), so "fees are higher than other colleges" is detected as Tamil (found while measuring docs/79) | later change (with P1-1) |
| P2-1 | P2 | Long answers to short questions, unrequested callback offers | later change |
| P2-2 | P2 | Chips and videos only when relevant (re-measure) | later change |
| P3-1 | P3 | Knowledge metadata for every handbook section (category, effective date, approval status, superseded) | later change |

## 6. Needs a decision or approval from the university

| Item | Why |
|---|---|
| ECET for lateral entry: which ECET is accepted, minimum diploma marks, diploma-to-branch mapping, documents, whether any route exists without ECET | the testers' notes say ECET is required; nothing else is in the sources |
| Refund on cancelling admission: the approved written policy and how it fits applicable refund regulations | stated by the university, not in any document the bot has |
| Management quota seats per programme | not published; the bot says nothing about seat numbers or charges |
| One admissions email: `info@sru.edu.in` (used by the bot's config) or `admissions@sru.edu.in` (also in handbook 09) | two emails confused students |
| Counsellor hours | admin settings default to Mon–Sat 09:00–18:00; handbook 01 says the office works till 5:30 PM |
| Bus: route list and pickup points, route-wise charges, evening departure (5:00 PM vs 5:40 PM in handbook 01), registration | the circular prints one amount (₹30,000 a year) |
| Placement figures: offers or students, on-campus or off-campus, and the source document | the registry called it an "Official Placement Audit"; no such document is in the sources |
| AGENTS.md rule 22 (positive advocacy) versus the brief's §17 (honest, neutral comparisons) | the brief is newer; the next change follows it unless told otherwise |
