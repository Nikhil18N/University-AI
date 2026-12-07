/**
 * Revoked sessions (Dec 2026).
 *
 * Session and conversation IDs from the real conversation exports in the git history are public, so the API refuses
 * them with HTTP 410 and `{"code": "session_revoked"}` (backend/app/revoked_ids.py). A browser that still holds such
 * an ID starts a new session and reloads once; the old chat is not shown again.
 *
 * The guard wraps window.fetch once at startup, so every API call (chat, profile, recovery, conversations) is covered
 * without changing each call site.
 */
import type { SafeStorage } from "./safeStorage";

export const SESSION_REVOKED_CODE = "session_revoked";
const RELOAD_GUARD_KEY = "sru_revoked_session_reload_at";
const RELOAD_GUARD_MS = 60_000;

/** True when the API refused the request because its session or conversation ID was revoked. */
export async function isRevokedSessionResponse(res: Response): Promise<boolean> {
  if (res.status !== 410) return false;
  try {
    const body = await res.clone().json();
    return body?.code === SESSION_REVOKED_CODE;
  } catch {
    return false;
  }
}

export interface RecoverDeps {
  /** Rotate to a new session ID (hooks/useSession.ts startFreshSession). */
  startFresh: () => string;
  /** Per-tab storage for the reload guard (utils/safeStorage.ts safeSession). */
  storage: Pick<SafeStorage, "getItem" | "setItem">;
  reload?: () => void;
  now?: () => number;
}

/**
 * Start a new session and reload the page, at most once a minute (a second 410 right after a reload is not
 * answered with another reload). Returns true when it reloaded.
 */
export function recoverFromRevokedSession(deps: RecoverDeps): boolean {
  const { startFresh, storage, reload = () => window.location.reload(), now = Date.now } = deps;
  const last = Number(storage.getItem(RELOAD_GUARD_KEY) || 0);
  if (now() - last < RELOAD_GUARD_MS) return false;
  storage.setItem(RELOAD_GUARD_KEY, String(now()));
  startFresh();
  reload();
  return true;
}

function requestUrl(input: RequestInfo | URL): string {
  if (typeof input === "string") return input;
  if (input instanceof URL) return input.href;
  return input.url;
}

/** Wrap `target.fetch` so a revoked-session answer from the API starts a new session. Installed once. */
export function installRevokedSessionGuard(
  apiBase: string,
  target: { fetch: typeof fetch },
  recover: () => boolean,
): void {
  if ((target.fetch as { __revokedGuard?: boolean }).__revokedGuard) return;
  const original = target.fetch.bind(target);
  const guarded = async (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
    const res = await original(input, init);
    if (res.status === 410 && requestUrl(input).startsWith(apiBase) && (await isRevokedSessionResponse(res))) {
      recover();
    }
    return res;
  };
  (guarded as { __revokedGuard?: boolean }).__revokedGuard = true;
  target.fetch = guarded as typeof fetch;
}
