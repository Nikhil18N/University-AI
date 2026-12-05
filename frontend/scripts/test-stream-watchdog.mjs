// Checks for the chat stream limits (src/utils/streamWatchdog.ts).
//   npm run test:stream
// 1. A stream that sends nothing for the idle limit is reported as stalled (the chat then offers Retry instead of a
//    blinking cursor forever); chunks that keep arriving, keep-alive comments included, are read normally.
// 2. A request with no response within the wait limit is given up with ResponseWaitTimeout; the student's own stop
//    still aborts as before (AbortError) and still cancels the body after the response arrived.
import assert from "node:assert/strict";
import { fetchWithin, readOrStall, ResponseWaitTimeout, STREAM_IDLE_MS, STREAM_STALLED } from "../src/utils/streamWatchdog.ts";

let passed = 0;
const ok = (cond, label) => {
  assert.ok(cond, label);
  passed++;
};
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// --- readOrStall -------------------------------------------------------------------------------------------------
const encoder = new TextEncoder();
const scriptedReader = (steps) => {
  // steps: strings (chunks) and numbers (pauses in ms); then the stream ends
  let i = 0;
  return {
    async read() {
      while (i < steps.length && typeof steps[i] === "number") await sleep(steps[i++]);
      if (i >= steps.length) return { value: undefined, done: true };
      return { value: encoder.encode(steps[i++]), done: false };
    },
  };
};

{
  const reader = scriptedReader(["data: {\"type\":\"start\"}\n\n", 20, ": keep-alive\n\n", 20, "data: {\"type\":\"done\"}\n\n"]);
  const seen = [];
  while (true) {
    const chunk = await readOrStall(reader, 200);
    ok(chunk !== STREAM_STALLED, "A stream with steady chunks and keep-alives is never reported as stalled");
    if (chunk.done) break;
    seen.push(new TextDecoder().decode(chunk.value));
  }
  ok(seen.length === 3 && seen[1].startsWith(":"), "Every chunk, the keep-alive comment included, is read in order");
}

{
  // The first bullet arrives, then nothing: the case from the stuck widget answer
  const reader = { read: () => new Promise(() => {}) };
  const started = Date.now();
  const chunk = await readOrStall(reader, 60);
  ok(chunk === STREAM_STALLED, "A silent stream is reported as stalled");
  ok(Date.now() - started < 1000, "…after the idle limit, not later");
}

{
  // A read that fails (connection dropped) still rejects as before
  const reader = { read: () => Promise.reject(new TypeError("network error")) };
  await assert.rejects(readOrStall(reader, 200), /network error/);
  passed++;
}

ok(STREAM_IDLE_MS >= 20_000 && STREAM_IDLE_MS <= 60_000,
   "The idle limit leaves room for at least two server keep-alives (every 10 s) before giving up");

// --- fetchWithin -------------------------------------------------------------------------------------------------
// Like fetch to a server that never answers: rejects with AbortError when its signal aborts (at once if it already has)
const neverAnswers = (signal) =>
  new Promise((_, reject) => {
    const abort = () => reject(new DOMException("aborted", "AbortError"));
    if (signal.aborted) abort();
    else signal.addEventListener("abort", abort, { once: true });
  });

{
  const outer = new AbortController();
  await assert.rejects(fetchWithin(neverAnswers, 50, outer.signal), (err) => err instanceof ResponseWaitTimeout);
  passed++;
}

{
  const outer = new AbortController();
  const pending = fetchWithin(neverAnswers, 5_000, outer.signal);
  setTimeout(() => outer.abort(), 20);
  await assert.rejects(pending, (err) => err.name === "AbortError" && !(err instanceof ResponseWaitTimeout));
  passed++;
}

{
  const outer = new AbortController();
  outer.abort();
  await assert.rejects(fetchWithin(neverAnswers, 5_000, outer.signal), (err) => err.name === "AbortError");
  passed++;
}

{
  // A response that arrives in time is returned; the student's stop still reaches the body read afterwards,
  // and the wait limit no longer applies once the response has started.
  const outer = new AbortController();
  let bodySignal;
  const answers = async (signal) => {
    bodySignal = signal;
    await sleep(10);
    return { ok: true, status: 200 };
  };
  const res = await fetchWithin(answers, 40, outer.signal);
  ok(res.status === 200, "A response within the limit is returned");
  await sleep(80);
  ok(!bodySignal.aborted, "The wait limit does not cut a stream that already started");
  outer.abort();
  ok(bodySignal.aborted, "The student's stop still cancels the stream after the response arrived");
}

{
  const outer = new AbortController();
  await assert.rejects(fetchWithin(() => Promise.reject(new TypeError("Failed to fetch")), 5_000, outer.signal),
                       /Failed to fetch/);
  passed++;
}

console.log(`stream watchdog: ${passed} checks passed`);
