# 70 — Revoked session IDs from the public git history (7 Dec 2026)

## The problem
In November 2026 real conversation exports were committed to this repository, which is public:
`evaluation/all_conversations_raw.json`, `all_conversations.jsonl`, `conversation_analysis.json`,
`corrected_examples.jsonl` and `original_conversations.md`. Commit f9b7c81 (1 Dec) removed them from the tree, but
every earlier version stays readable in the git history (and in forks made before that date).

A session ID is the only key to a student's data. The widget keeps it in the browser and sends it with each
request, and the API returns that student's details to anyone who sends it: `GET /api/v1/agent/recovery-context`
returns the student's name, programme, board, marks and scholarship; `GET /api/v1/agent/profile` returns the saved
contact details. The exports hold 468 distinct session and conversation IDs, so each of those students' data was one
request away for anyone reading the history.

## What changed
* **The API refuses those IDs** (`backend/app/revoked_ids.py`, `RevokedIdMiddleware`). A request that carries one
  gets HTTP 410 `{"code": "session_revoked", "detail": "This chat has expired. Please start a new chat."}`. The
  check runs before any route and covers every way a request carries an ID:
  * `session_id` / `conversation_id` in the query string or a JSON body;
  * the `X-Session-Id` header;
  * the conversation ID in `/api/v1/conversations/{id}`, `/api/v1/shared/{id}`,
    `/api/v1/memory/pending-tasks/{id}` and `/api/v1/memory/conversations/{id}/summary`.

  Other IDs (message, image or ad IDs) are never checked, so nothing else changes. Admin routes (`/api/v1/admin`,
  which need the admin key) are not checked either, so the admin console still shows those conversations. The
  middleware sits inside CORS, so the browser can read the 410.
* **Only hashes are stored.** `backend/data/security/revoked_id_hashes.txt` holds the SHA-256 of each ID
  (lower-cased), never the IDs. `backend/scripts/build_revoked_id_list.py` rebuilds it from the git history and
  `--check` confirms the committed file is current.
* **The widget moves on by itself** (`frontend/src/utils/revokedSession.ts`, installed in `main.tsx`). Every API
  response passes through a small `fetch` guard; a 410 `session_revoked` starts a new session (the same
  `startFreshSession` as "Start afresh") and reloads once. A second 410 within a minute does not reload again, so it
  can never loop. A student whose old ID was in the export sees a new chat; the old one is not shown.

## What this does not do
* It does not remove the files from the git history. That needs a history rewrite and force-push by the repository
  owner, and GitHub Support to drop cached pull-request views; forks keep their own copies. Making the repository
  private stops new readers of this repository but not of the forks.
* Rows in the production database are not deleted; they are simply unreachable through the public API.

## Tests
* `backend/tests/test_revoked_ids.py` (18 tests): every way of sending a revoked ID gets 410 (query, header, JSON
  body, conversation paths); other IDs and the request body pass unchanged; IDs in other positions (media, message)
  are ignored; admin routes are not affected; the real app's 410 carries CORS headers; the committed list holds only
  hashes and matches the git history.
* `frontend/scripts/test-revoked-session.mjs` (`npm run test:revoked`, part of `npm test`; 12 checks): the 410 is
  recognised, the session is replaced and the page reloaded once, with no loop and no effect on other answers.
* `frontend/e2e/revoked-session.spec.ts` (browser): a widget that starts with a revoked ID ends on a new session
  after exactly one reload, and only the new ID is sent afterwards.
