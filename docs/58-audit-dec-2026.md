# 58 — Audit of the v4.19.x work, and clean-up of old cards and data (1 Dec 2026)

Scope: everything merged on 30 Nov – 1 Dec 2026 (PRs #62, #67, #68, #69) and the library PR #70, about 64 files.
Tools used: the `code-review` skill over the whole range; the project skills (`sru-agent-architecture`,
`sru-admissions-policy`, `sru-memory-state`, `sru-security-privacy`) as the rules to check against; the Playwright
MCP browser for the widget; the UI/UX Pro Max checklist (contrast, touch targets, accessible names); the real-model
golden set (`evals/run_eval.py`, also driven by promptfoo). Context7 could not connect from this environment.

## Findings and fixes
| # | Severity | Where (PR) | Problem | Fix |
| --- | --- | --- | --- | --- |
| 1 | important | `agent.py` (#62) | "90% in 12th, applying **for** B.Tech" saved 90 as a *degree* percentage | `names_own_degree_mark`: only the student's own degree ("in my degree", "B.Tech marks"); a 12th / Inter / board mention always means 12th marks |
| 2 | important | `fee_journey.py` (#68) | "None of these" at the concession step kept earlier picks in the fee | clears the `concessions` list too |
| 3 | important | `api.ts` / `ChatPage.tsx` | a stream cut before its final event left the send lock on: later messages were silently dropped | a cut-off stream is an error ("The answer was cut off. Please tap Retry."), which releases the lock |
| 4 | important | `ChatPage.tsx` | a send cancelled by New chat could release the lock of a newer send (double send possible again) | each send owns the lock (`sendOwnerRef`); only the owner releases it; New chat clears ownership |
| 5 | important | `router.py` | a turn that completed while the student refreshed was missing from history (its callback / state were applied) | a completed turn is always saved; only sending to the closed connection is skipped |
| 6 | important | `tools.py` (#62) | "would I also be eligible for BBA?" deleted a finished B.Tech fee evaluation | the eligibility tool keeps marks it is given, never deletes a finished evaluation or moves the programme away from it |
| 7 | nit | `fee_journey.py` (#68) | "With 40% merit scholarship…" said to students without it | wording follows the student's actual scholarship |
| 8 | nit | `fees.py`, `fee_journey.py` (#68) | flag "whether they can be combined is decided…" contradicted the 2-concession rule; summary listed one of two picks | flag reworded (each is applied after proof is verified); summary lists every pick |
| 9 | nit | `library.py` (#70) | "Is the library open on Sunday?" got the showcase card; a failed file read was cached | hours questions keep the exact-hours answer; a failed read is retried |
| 10 | nit | `router.py` | lock eviction could drop a lock a woken turn was about to take (two turns of one chat at once) | locks are dropped only with no holder or waiter |
| 11 | UI | widget, library card | four small texts under 4.5:1 contrast (credits 3.78, placeholder 2.83, library source 3.07, eyebrow 3.79) | darkened: 5.43, 5.01, 5.43, 4.83 |

Tests: `tests/test_v419_audit_fixes.py` (17).

## Old cards and data removed
| Removed | Why it was safe |
| --- | --- |
| Frontend renderers `book_campus_visit`, `campus_visit_form`, `session_recovery`, `sru_comparison`, `ad`, `fee_scholarship_form` (and the `AgentCampusVisitCard`, `FeeScholarshipFormCard` components, ~270 lines) | no current code sends these card types (checked across the backend). Old saved chats that contain them show the message text without that card. |
| `SRU_ADVANTAGE_CARD` (backend) | never sent; only referenced by two tests, which now check the live cards |
| `backend/data/fast_responses.md` | a test file ("This is a test file for Open Knowledge Format"); not in the knowledge index |
| `backend/data/stress_test_results.json` | output of an old stress-test run; now git-ignored so a new run is never committed |

**Not deleted:** student chats, leads and profiles in the database. Those are real records; removing them needs an
explicit decision (and a backup) from the project owner. Old cached answers no longer need deleting: the answer cache
key now carries the prompt and answer versions (PR #70), so older entries are never served.

## Checked and fine
* Widget in the Playwright browser: accessible names on every header button, the status line, the disclaimer note;
  the contact steps, then the library answer with its card. The only console error is Google Fonts being blocked by
  this sandbox's network.
* The four new test files from the audited PRs pass; the full backend suite and the frontend build, lint and tests
  pass (see the PR).
