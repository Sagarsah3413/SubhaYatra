/**
 * Attach the signed-in user's Clerk session token to every backend request.
 *
 * The backend verifies `Authorization: Bearer <clerk session jwt>` and derives
 * the user id from it (client-sent `X-Clerk-User-Id` headers are not trusted).
 * Rather than threading `getToken()` through every call site, this wraps
 * `window.fetch` and axios once at startup.
 *
 * Rules:
 *   - only requests to our own API origin (`API_URL`) get the token;
 *   - an explicit `Authorization` header (e.g. the admin JWT) is never replaced;
 *   - anonymous users and Clerk-less builds send requests unchanged.
 */
import axios from 'axios';
import { API_URL } from '../config/api';

const API_ORIGIN = (() => {
  try {
    return new URL(API_URL, window.location.origin).origin;
  } catch {
    return null;
  }
})();

function isApiRequest(url) {
  if (!API_ORIGIN || !url) return false;
  try {
    return new URL(url, window.location.origin).origin === API_ORIGIN;
  } catch {
    return false;
  }
}

async function getClerkToken() {
  try {
    const session = window.Clerk?.session;
    return session ? await session.getToken() : null;
  } catch {
    return null;
  }
}

let installed = false;

export function installAuthFetch() {
  if (installed || typeof window === 'undefined') return;
  installed = true;

  const nativeFetch = window.fetch.bind(window);
  window.fetch = async (input, init = {}) => {
    const url = typeof input === 'string' ? input : input?.url;
    if (!isApiRequest(url)) return nativeFetch(input, init);

    const headers = new Headers(
      init.headers || (input instanceof Request ? input.headers : undefined)
    );
    if (!headers.has('Authorization')) {
      const token = await getClerkToken();
      if (token) headers.set('Authorization', `Bearer ${token}`);
    }
    return nativeFetch(input, { ...init, headers });
  };

  axios.interceptors.request.use(async (config) => {
    const url = config.baseURL ? new URL(config.url || '', config.baseURL).href : config.url;
    if (isApiRequest(url) && !config.headers?.Authorization) {
      const token = await getClerkToken();
      if (token) config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  });
}
