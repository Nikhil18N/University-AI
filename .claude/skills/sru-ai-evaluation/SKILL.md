---
name: sru-ai-evaluation
description: Running and extending SRU Buddy's real-model evaluation (golden set, simulations, promptfoo, token and cost accounting). Use before claiming an answer-quality improvement or adding eval questions.
---

# AI evaluation

- Deterministic first: unit tests (`backend/tests/`) and the fee-calculator checks need no model.
- Real-model evals measure understanding, factual accuracy, multilingual replies and tool selection. The golden set
  and runner live in `evals/`; promptfoo is a dev-only tool (`evals/package.json`, pinned version).
- Every golden item names its expected fact and its source handbook file. Unanswerable items expect an honest
  "could not be verified". Students and phone numbers are synthetic.
- Runs must be resumable (quota can run out mid-run) and must record input, output, cached and reasoning tokens
  separately. A run skipped or cut short by quota or the time limit (`--max-minutes`; CI uses 25) is reported
  as incomplete, never as passed. A normal 50-item PR run takes about 7 minutes; much longer means something
  else is using the key (e.g. start-up re-embedding), so read the per-item seconds in the log.
- Before/after: same golden set, seed, model and prompt version; repeat runs to measure noise; a change counts only
  if the difference is larger than the noise.
- Never add a keyword answer just to pass a golden question; fix understanding, retrieval or memory instead.
- The older simulations (`e2e/student_simulation_*.py`) score code paths; with no key they use a stand-in model whose
  turns are not judged.
