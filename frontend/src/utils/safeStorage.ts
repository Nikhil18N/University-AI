/**
 * localStorage / sessionStorage that never throw (Dec 2026 audit, finding 9).
 *
 * A browser can block storage for the widget: third-party cookies blocked for the iframe, a strict privacy setting,
 * an enterprise policy. Then even reading `window.localStorage` throws a SecurityError, and a read during the first
 * render used to leave the widget blank. These wrappers fall back to memory for the rest of the page, so the widget
 * still opens and keeps one stable session ID until the page is closed; with working storage they behave exactly
 * like the real thing.
 */
type Kind = "localStorage" | "sessionStorage";

export interface SafeStorage {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
  removeItem(key: string): void;
  /** False when the browser refused this storage (values then last only for this page). */
  persistent(): boolean;
}

function backing(kind: Kind): Storage | null {
  try {
    const store = typeof window !== "undefined" ? window[kind] : undefined;
    return store ?? null;
  } catch {
    return null; // SecurityError: storage is blocked for this page
  }
}

function make(kind: Kind): SafeStorage {
  const memory = new Map<string, string>();
  return {
    getItem(key) {
      try {
        const stored = backing(kind)?.getItem(key);
        if (stored !== null && stored !== undefined) return stored;
      } catch {
        /* blocked or broken: use this page's copy */
      }
      return memory.has(key) ? (memory.get(key) as string) : null;
    },
    setItem(key, value) {
      memory.set(key, String(value));
      try {
        backing(kind)?.setItem(key, String(value));
      } catch {
        /* blocked or full: kept in memory for this page */
      }
    },
    removeItem(key) {
      memory.delete(key);
      try {
        backing(kind)?.removeItem(key);
      } catch {
        /* blocked */
      }
    },
    persistent() {
      try {
        const store = backing(kind);
        if (!store) return false;
        const probe = "__sru_storage_probe__";
        store.setItem(probe, "1");
        store.removeItem(probe);
        return true;
      } catch {
        return false;
      }
    },
  };
}

export const safeLocal: SafeStorage = make("localStorage");
export const safeSession: SafeStorage = make("sessionStorage");
