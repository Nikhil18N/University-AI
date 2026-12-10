# Live model eval: time limit, live progress, one run per key, stuck-run diagnosis (Dec 2026)

## What was wrong

- The first four real runs of `.github/workflows/live-eval.yml` (#54 on main, #55-#57 on PRs #92-#94, 7 Dec 2026)
  were all **cancelled** at the job's 40-minute `timeout-minutes`. None reported a pass, a fail or a score.
- The log showed nothing from the eval step. Output went through `tail -200`, which prints only after the run ends,
  so a cancelled run printed nothing at all.
- **The questions are not slow.** The accepted baseline run (`20261130-0951-pr`) answered all 50 in 6.5 minutes:
  2.8 s per item on average, plus the 4 s pause.
- **Cause: the agent froze.** A local run of the same questions stopped making progress. A stack dump showed the main
  thread inside `citations.safe_stream_cut` (`ctx-placement-followup`).
  - The stream-cut regex takes exponential time on a cited handbook file name, so the event loop stayed blocked.
  - The same freeze can hit production. Fixed separately: `docs/73-stream-cut-freeze-dec-2026.md`.
- **Possible extra load on the key** (not measured in CI):
  - Before PR #94, every start re-embedded all 16 handbook files on the same testing key (checked at commit
    7366c5d: its fingerprint did not match the handbook).
  - Several runs also used the key at the same time.

## What changed

- **Time limit** (`evals/run_eval.py`):
  - `--max-minutes N`, or `EVAL_MAX_MINUTES`, stops the run after N minutes, counted from the app's start. It stops
    even in the middle of an item.
  - That item is cancelled and not recorded, so `--resume <run_id>` runs it again.
  - The run is marked `incomplete_time`, exits with code 2 (incomplete, never a pass) and writes its summary with
    what was scored.
  - CI sets `EVAL_MAX_MINUTES=25`.
- **Stuck runs:**
  - The time limit can only cancel an item when the event loop is free. Synchronous code that never yields, like
    the regex above, blocks it.
  - The workflow therefore runs the eval under `timeout`, 3 minutes after the eval's own limit.
  - `run_eval.py` registers `faulthandler` for SIGTERM. On the way out it prints every thread's stack, which shows
    exactly where the run was stuck.
  - The job then reports **STUCK** (exit 124), not a blank "cancelled".
- **Live progress.**
  - Each item prints `[n/50] id: PASS (3.1s) {checks}` with its own seconds. A slow item is visible at once.
  - The workflow runs Python unbuffered (`-u`) and filters INFO/DEBUG lines with `grep --line-buffered`. It no
    longer uses `tail`.
  - The first line states the number of items and the time limit.
- **One run per key.**
  - The eval job is in the concurrency group `live-eval-testing-key` (`cancel-in-progress: false`), so two runs
    never share the testing key's rate limit.
  - GitHub keeps only the newest waiting run in a group. If a third run queues while one is running and one is
    waiting, the older waiting run is cancelled (grey, not passed). Re-run it from Actions if it is still needed.
  - A new push to the same PR still cancels that PR's older run (the workflow-level group).
- **Gate.**
  - `gate()` reports `incomplete_time` separately from `incomplete_quota`; both exit with code 2.
  - The Summary step names quota, the time limit or STUCK.

## Tests

`backend/tests/test_live_eval_gate.py`, with a mocked model and nothing sent to a real model:

- A stalled reply stops the run at the time limit. The run exits 2 (`incomplete_time`) and keeps the item that
  finished. The stalled item is not recorded, and the item after it is never started.
- Progress lines carry each item's seconds.
- `within_time_limit()`:
  - returns the result with or without a limit;
  - returns `None` for a stall or a deadline already passed;
  - leaves no "coroutine was never awaited" warning;
  - re-raises an item's own timeout instead of treating it as the run's limit.
- A child process stuck in a busy loop is sent SIGTERM. It stops, and its stderr names the function it was stuck in.
- `incomplete_time` is never a pass.

Workflow step, dry-run locally with stand-in runners (the real eval needs the key):

- Progress lines stream one by one.
- An incomplete run's exit code 2 reaches the Summary step.
- A stuck runner is stopped by `timeout` with exit 124, and its stack is printed.

## Running it

- Normal run: about 7 minutes in CI after set-up. From Actions: **Live model eval → Run workflow**.
- Runs that stopped early:
  - INCOMPLETE at the time limit: the seconds on the last progress lines show what was slow.
  - STUCK: the thread stacks at the end of the step's log show the line.
  - Quota: wait for the key's quota to reset, then re-run.
- Locally: `python evals/run_eval.py --subset pr --max-minutes 25`. Then `--resume <run_id>` continues an
  incomplete run.
