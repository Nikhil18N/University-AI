# 69 — Answers that stop mid-stream: keep-alive and stall limits (5 Dec 2026)

## What the student saw
The widget answered "I'm new to SR University … campus facilities, student life, clubs and events?" with its first
bullet ("**Campus facilities:** …") and then showed a blinking cursor for good. Nothing else arrived, no error was
shown, and the send box stayed locked.

## Why it could hang forever
Two separate things combine:

1. **Something on the server stops sending.** Causes seen or fixed in this period:
   * a model stream that stops sending chunks (PR #82 ends such a turn with a clean `done` and the safe part of the
     answer);
   * ChromaDB work that blocked the event loop, so every open stream stalled at once (PRs #81, #84, #85);
   * the server instance being restarted or put to sleep (a deploy, running out of memory, the free plan's idle
     sleep). On 5 Dec 2026 the new Render backend accepted connections but did not answer `/ping` for several
     minutes. That fits a server that is starting up or was restarted.
2. **The widget had no limit.** `sendMessageStream` waited on `reader.read()` with no timeout. An open connection
   that sends nothing never ends, so the widget kept waiting and showed the cursor. The server sent nothing while a
   turn was working, so the widget could not tell a slow turn from a dead connection.

Server-side fixes can only cover the cases they know about. A restarted instance or a dropped connection sends no
final event at all. The widget therefore needs its own limit, and the server needs to show that it is still working.

## What changed
* **Server keep-alive** (`backend/app/sru_agent/router.py`, `_with_keepalive`). While a turn is working,
  `/api/v1/agent/stream` sends an SSE comment (`: keep-alive`) after every `AGENT_SSE_KEEPALIVE_SECONDS` (default
  10) without an event. Comments carry no data, and SSE parsers, the widget's included, ignore them.
  * The stream runs in one task of its own, so its context and cleanup (the edit rollback) behave as before.
  * Its errors reach the response as before.
  * A response that stops early (the student left) cancels the turn, as before.
  * `0` turns the keep-alive off.
* **Widget stall limit** (`frontend/src/utils/streamWatchdog.ts`, used by `services/api.ts`):
  * **No bytes for 30 seconds** (`STREAM_IDLE_MS`; no event and no keep-alive) means the stream is dead. The widget
    closes it, keeps the words that arrived and shows "The answer was cut off. Please tap Retry." When no words had
    arrived it shows "SRU Buddy is taking too long to answer. Please tap Retry." Either way the send box is free again.
  * **No response at all for 100 seconds** (`RESPONSE_WAIT_MS`, longer than a cold start) gives the request up with
    the existing "Connection timed out (backend is waking up from sleep). Please tap Retry." (Dec 2026, docs/81:
    60 seconds and "The server did not answer in time. Please tap Retry." now that the server never sleeps.)
  * Stopping the answer yourself works as before.

30 seconds is three missed keep-alives. A turn's model work is limited by `AGENT_TOTAL_TIMEOUT` (22 seconds by
default), so a working turn is never cut.

## What this does not fix
The limit turns an endless wait into a clear Retry within 30 seconds. It cannot finish an answer the server never
sends. Answers that stop because the instance restarts or sleeps go away only with steadier hosting: an instance
that does not sleep and has enough memory for the app, ChromaDB and the embedding model.

## Tests
* `backend/tests/test_sse_keepalive.py` (8 tests):
  * a slow gap gets keep-alive comments between events, and a fast stream gets none;
  * the keep-alive can be turned off;
  * errors still reach the response;
  * a turn cancelled from inside ends the response instead of being kept alive;
  * closing the response early cancels the turn;
  * the endpoint keeps a slow turn alive while `data:` lines still parse as start, token, done.
* `frontend/scripts/test-stream-watchdog.mjs` (`npm run test:stream`, part of `npm test`; 16 checks):
  * a silent stream is reported as stalled, and steady chunks and keep-alives are not;
  * read errors pass through;
  * a request with no response is given up, while the student's own stop still aborts and still reaches the body.
* `frontend/e2e/stream-stall.spec.ts` (browser):
  * a local server sends the start event and the first bullet, then nothing;
  * the widget keeps the bullet and shows "The answer was cut off. Please tap Retry." after the limit, not before;
  * it closes the connection, and the send box is usable again.
  * The same test fails against the previous `api.ts`: the cut-off message never appears and the cursor keeps
    blinking.
