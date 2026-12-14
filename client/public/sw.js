/* SubhaYatra service worker: keeps saved trip packs readable offline.
 *
 * Scope is deliberately narrow. Only trip-pack pages (/trip/*), the trip-pack API
 * (/api/trips/*) and the app files the pack page asked us to save are handled;
 * every other request goes straight to the network untouched.
 * Strategy: network first (fresh conditions when online), cache as fallback. */

const CACHE = 'subhayatra-trip-packs-v1';
const MATCH = { ignoreVary: true, ignoreSearch: false };

self.addEventListener('install', () => self.skipWaiting());

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys.filter((k) => k.startsWith('subhayatra-trip-packs-') && k !== CACHE)
      .map((k) => caches.delete(k)));
    await self.clients.claim();
  })());
});

const isTripPage = (url, req) => req.mode === 'navigate' && url.origin === self.location.origin
  && url.pathname.startsWith('/trip/');
const isTripApi = (url) => /\/api\/trips\/[A-Za-z0-9_-]+$/.test(url.pathname);

async function networkFirst(req, { fallbackToShell = false } = {}) {
  const cache = await caches.open(CACHE);
  try {
    const res = await fetch(req);
    if (res.ok) await cache.put(req.url, res.clone());
    return res;
  } catch (err) {
    const hit = await cache.match(req.url, MATCH);
    if (hit) return hit;
    if (fallbackToShell) {
      const shell = await cache.match('/index.html', MATCH);
      if (shell) return shell;
    }
    throw err;
  }
}

async function cacheFallback(req) {
  try {
    return await fetch(req);
  } catch (err) {
    const hit = await (await caches.open(CACHE)).match(req.url, MATCH);
    if (hit) return hit;
    throw err;
  }
}

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (isTripPage(url, req)) {
    event.respondWith(networkFirst(req, { fallbackToShell: true }));
  } else if (isTripApi(url)) {
    event.respondWith(networkFirst(req));
  } else if (url.origin === self.location.origin && url.pathname.startsWith('/assets/')) {
    // Hashed build files: only fall back to the cache when the network is gone.
    event.respondWith(cacheFallback(req));
  }
});

// The pack page sends { type: 'CACHE_TRIP', urls: [...] } from "Save for offline".
self.addEventListener('message', (event) => {
  const data = event.data || {};
  if (data.type !== 'CACHE_TRIP' || !Array.isArray(data.urls)) return;
  const reply = (msg) => (event.ports && event.ports[0] ? event.ports[0].postMessage(msg) : null);
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    const results = await Promise.all(data.urls.slice(0, 60).map(async (u) => {
      try {
        const res = await fetch(u, { cache: 'no-cache' });
        if (!res.ok) return false;
        await cache.put(u, res);
        return true;
      } catch {
        return false;
      }
    }));
    reply({ type: 'CACHED', saved: results.filter(Boolean).length, total: results.length });
  })());
});
