/**
 * Browser session handling.
 *
 * - The access token (15 min) lives only in memory — never in localStorage —
 *   so an XSS bug can't read a long-lived credential from storage.
 * - The refresh token is an httpOnly cookie set by the API (path /api/auth/).
 *   JavaScript never sees it; `refresh()` asks the API to rotate it.
 * - `mt_session` in localStorage is only a non-secret hint ("a session cookie
 *   probably exists") so the app knows whether to attempt a silent refresh
 *   on page load.
 */

export const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api';

const SESSION_HINT = 'mt_session';
// Pre-cookie builds stored tokens here; migrated once, then removed.
const LEGACY_ACCESS = 'access_token';
const LEGACY_REFRESH = 'refresh_token';

let accessToken: string | null = null;
let inflight: Promise<string | null> | null = null;
const listeners = new Set<() => void>();

function safeGet(key: string): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

function safeSet(key: string, value: string | null) {
  try {
    if (value === null) localStorage.removeItem(key);
    else localStorage.setItem(key, value);
  } catch {
    /* storage unavailable — the in-memory token still works for this tab */
  }
}

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

async function requestRefresh(): Promise<Response> {
  const legacy = safeGet(LEGACY_REFRESH);
  return fetch(`${API_URL}/auth/token/refresh/`, {
    method: 'POST',
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
      'X-Requested-With': 'XMLHttpRequest',
    },
    // One-time migration: a token from an older build is sent in the body;
    // the API answers by setting the httpOnly cookie.
    body: legacy ? JSON.stringify({ refresh: legacy }) : '{}',
  });
}

async function doRefresh(): Promise<string | null> {
  try {
    let resp = await requestRefresh();
    if (resp.status === 401 && !safeGet(LEGACY_REFRESH)) {
      // Another tab may have rotated the cookie a moment ago; the browser now
      // holds the new one, so one retry succeeds instead of logging out.
      await sleep(400);
      resp = await requestRefresh();
    }
    if (!resp.ok) {
      session.clear();
      return null;
    }
    const data = await resp.json();
    safeSet(LEGACY_REFRESH, null);
    safeSet(LEGACY_ACCESS, null);
    session.setAccess(data.access);
    return data.access as string;
  } catch {
    // Network error (e.g. server waking up): keep the hint so we retry later.
    return null;
  }
}

export const session = {
  getAccess(): string | null {
    return accessToken;
  },

  setAccess(token: string) {
    accessToken = token;
    safeSet(SESSION_HINT, '1');
    listeners.forEach((fn) => fn());
  },

  /** Forget everything client-side (the API clears the cookie on logout). */
  clear() {
    accessToken = null;
    safeSet(SESSION_HINT, null);
    safeSet(LEGACY_ACCESS, null);
    safeSet(LEGACY_REFRESH, null);
    listeners.forEach((fn) => fn());
  },

  /** True if we hold an access token or a refresh cookie probably exists. */
  hasSession(): boolean {
    return !!accessToken || safeGet(SESSION_HINT) === '1' || !!safeGet(LEGACY_REFRESH);
  },

  /** Get a fresh access token via the refresh cookie (deduplicated). */
  refresh(): Promise<string | null> {
    if (!inflight) {
      inflight = doRefresh().finally(() => {
        inflight = null;
      });
    }
    return inflight;
  },

  /** A usable access token: the current one, or a refreshed one. */
  async ensureAccess(): Promise<string | null> {
    if (accessToken) return accessToken;
    if (!session.hasSession()) return null;
    return session.refresh();
  },

  subscribe(fn: () => void): () => void {
    listeners.add(fn);
    return () => {
      listeners.delete(fn);
    };
  },
};
