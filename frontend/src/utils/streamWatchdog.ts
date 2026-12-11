/**
 * Limits for reading a chat answer stream (Dec 2026).
 *
 * A widget answer stopped after its first bullet and showed a blinking cursor for good: the connection stayed open
 * but nothing more arrived (a stalled model call or a server that was restarting), and the chat waited forever.
 * The server now sends an SSE keep-alive comment while a turn is still working (every 10 seconds by default), so a
 * stream that sends nothing at all for STREAM_IDLE_MS is dead and the chat offers Retry instead of waiting.
 */

/** No bytes at all (no event, no keep-alive) for this long: the stream is treated as dead. */
export const STREAM_IDLE_MS = 30_000;

/**
 * No response at all for this long after sending. The server starts its answer stream at once, so this only runs out
 * when the server is not answering. Dec 2026: 100 s while the free Render instance could take a minute to wake up;
 * 60 s now that the backend runs on an always-on instance (docs/81).
 */
export const RESPONSE_WAIT_MS = 60_000;

export const STREAM_STALLED = "stalled" as const;

/** Read the next chunk, or STREAM_STALLED when nothing arrives within `idleMs`. */
export async function readOrStall<T>(
  reader: { read(): Promise<T> },
  idleMs: number = STREAM_IDLE_MS
): Promise<T | typeof STREAM_STALLED> {
  let timer: ReturnType<typeof setTimeout> | undefined;
  const stalled = new Promise<typeof STREAM_STALLED>((resolve) => {
    timer = setTimeout(() => resolve(STREAM_STALLED), idleMs);
  });
  try {
    return await Promise.race([reader.read(), stalled]);
  } finally {
    clearTimeout(timer);
  }
}

/** The server sent no response within RESPONSE_WAIT_MS. */
export class ResponseWaitTimeout extends Error {
  constructor() {
    super("The server did not respond in time.");
    this.name = "ResponseWaitTimeout";
  }
}

/**
 * Start a request that is given up when no response arrives within `waitMs`. `outer` is the chat's own abort signal
 * (the student stopped or left): it still cancels the request and the body that follows. A wait that runs out
 * rejects with ResponseWaitTimeout; the student's own abort rejects as before (AbortError).
 */
export async function fetchWithin(
  start: (signal: AbortSignal) => Promise<Response>,
  waitMs: number,
  outer: AbortSignal
): Promise<Response> {
  const attempt = new AbortController();
  if (outer.aborted) attempt.abort();
  else outer.addEventListener("abort", () => attempt.abort(), { once: true });
  let timedOut = false;
  const timer = setTimeout(() => {
    timedOut = true;
    attempt.abort();
  }, waitMs);
  try {
    return await start(attempt.signal);
  } catch (err) {
    if (timedOut && !outer.aborted) throw new ResponseWaitTimeout();
    throw err;
  } finally {
    clearTimeout(timer);
  }
}
