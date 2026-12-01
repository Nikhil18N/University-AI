# 59 — Fixes for the 12 audit findings (Dec 2026)

Audited commit: `67e3d7a` (main). Branch: `fix/audit-12-findings`. Every fix goes through the real widget, API,
persistence and CI paths and has a test that fails on the audited code (checked by running each new test against the
old files). Test data is synthetic; no paid model call is made by any test (a fake model or a mocked provider).

| # | Finding | Fix | Proving tests |
| --- | --- | --- | --- |
| 1 | Public conversation export | Real exports removed; `audit_conversations.py` reads/writes only `evaluation/private/` (git-ignored); synthetic fixture; `scripts/check_no_conversation_exports.py` in CI | `tests/test_no_conversation_exports.py` |
| 2 | Tests flushed the app's Redis | Tests use only `TEST_REDIS_URL` (marked disposable, refused otherwise); `REDIS_URL` is never touched | `tests/test_redis_isolation.py` (sentinel key survives) |
| 3 | Scholarship score parsing | "92%", "12th 92%", "10+2: 92%", "920/1000" -> 92%; negatives refused; two scores -> asks which | `scripts/test-fee-calculator.mjs`, `e2e/calculator.spec.ts` |
| 4 | WhatsApp hostel total | Table, total, WhatsApp and Ask-Buddy read one engine answer for the chosen room; nothing shared while pending or failed; Retry | `e2e/calculator.spec.ts` (slow, failed + retry, room switch race, payload intercepted) |
| 5 | Unsupported academic years | Finance estimate only for a published year; otherwise `insufficient_data` + `available_academic_years` | `tests/test_finance_academic_year.py` (real route) |
| 6 | Handbook refresh removed valid documents | Replace by source file + version, verify, then retire; no text-based deletion; failure keeps old version | `tests/test_handbook_refresh.py` |
| 7 | Failed edit hid the original chat | Original archived only in the transaction that saves the replacement; rollback on failure/disconnect | `tests/test_edit_lifecycle.py` (PostgreSQL) |
| 8 | Incorrect or missing citations | Passage ids through generation/translation; claim-level support check (negation, amounts, dates); "could not verify" | `tests/test_citations.py` |
| 9 | Blank widget when storage is blocked | `utils/safeStorage.ts` everywhere; one in-memory session ID per page | `e2e/storage.spec.ts` |
| 10 | Lost PG marks across chats | `degree_percent` saved and offered ("78% in your degree"), separate from Class 12 marks | `tests/test_pg_marks_across_chats.py` |
| 11 | Ignored Chroma path | Absolute `CHROMA_PERSIST_DIR` used as given for reads, writes and the fingerprint | `tests/test_chroma_path.py` |
| 12 | Live eval passing at 0% | Baseline gate (`evals/baseline.json`, PR subset 86%), wrong fee amount / unconsented action fail alone, exit codes 0/1/2/3 | `tests/test_live_eval_gate.py` |

## Release verification
* **Journey in the browser** (`frontend/e2e/release/journey.spec.ts`, CI job `release-journey`): the real backend
  (`backend/tests/e2e/release_server.py`) with production-default settings, a fresh migrated database, a throwaway
  Redis database and a fake model. Calculate My Scholarship -> B.Tech CSE -> board, completed -> "12th 92%" -> MPC
  -> 30% scholarship -> final fee **₹2,63,000** (day scholar) -> non-AC 4-sharing **₹3,83,000** -> Share (the amount
  is drawn in the shared image) -> reopen the chat (same amount).
* **Campus question** (`tests/test_campus_question_release.py`): facilities and student life in one message are
  both answered, typed or tapped; no tour menu; no visit or callback saved. (This also fixes the reported reply
  "We offer two ways to explore our 170-acre campus" to that question.)
* **Migrations on a fresh database:** `alembic upgrade head` from an empty database (14 revisions, head
  `l2m3n4o5p678`), locally and in the release-journey CI job.
* `test_feedback_submission` passes and is back in the CI backend run.

## Not done here: owner-only actions
These need the repository owner's decision and access; nothing below was done by this change.
1. **Purge the five export files from Git history** (`git filter-repo` or BFG, then a force push, and ask forks
   and clones to re-clone). Removing them from the branch does not remove them from history or from forks.
2. **Invalidate the 20 exposed production session IDs** (delete or rotate those sessions in production). A session ID
   alone reads that student's profile and chats through the public API, so the exposed IDs stay usable until then.
3. Consider requiring more than the session ID for reading a student's profile and chats (a design change).
4. Configure the `GEMINI_EVAL_API_KEY` repository secret (a dedicated testing key) so the live eval runs; until
   then it is skipped (grey), never passed.
