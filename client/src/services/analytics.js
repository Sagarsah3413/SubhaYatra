/**
 * Product analytics — privacy-friendly, opt-in by env, no-op by default.
 *
 * Provider: Plausible (cookieless, no consent banner needed). Enable it by
 * setting `VITE_PLAUSIBLE_DOMAIN` (e.g. "subhayatra.app"); optionally
 * `VITE_PLAUSIBLE_SRC` for a self-hosted script. Page views are tracked
 * automatically by the script (it follows SPA history changes).
 *
 * Core funnel events (keep names stable — dashboards depend on them):
 *   trip_starter_submit       homepage "Where can I go in <month>?"   { month }
 *   trip_starter_itinerary_click
 *   explore_filter_change     Explorer filter changed                 { filter, value }
 *   wishlist_add              place saved to wishlist                 { place_id }
 *   itinerary_saved           itinerary persisted to backend          { days, stops }
 *
 * Set `VITE_ANALYTICS_DEBUG=1` to log events to the console instead.
 */

const DOMAIN = import.meta.env.VITE_PLAUSIBLE_DOMAIN;
const SRC = import.meta.env.VITE_PLAUSIBLE_SRC || 'https://plausible.io/js/script.js';
const DEBUG = import.meta.env.VITE_ANALYTICS_DEBUG === '1';

let initialised = false;

export function initAnalytics() {
  if (initialised || typeof window === 'undefined') return;
  initialised = true;
  if (!DOMAIN) return;

  // Queue stub so events fired before the script loads are not lost.
  window.plausible =
    window.plausible ||
    function plausibleQueue(...args) {
      (window.plausible.q = window.plausible.q || []).push(args);
    };

  const script = document.createElement('script');
  script.defer = true;
  script.src = SRC;
  script.dataset.domain = DOMAIN;
  document.head.appendChild(script);
}

/**
 * Record a product event. Never throws; never blocks the UI.
 * @param {string} name
 * @param {Record<string, string|number|boolean>} [props]
 */
export function track(name, props) {
  try {
    if (DEBUG) console.info('[analytics]', name, props || {});
    if (DOMAIN && typeof window !== 'undefined' && window.plausible) {
      window.plausible(name, props ? { props } : undefined);
    }
  } catch {
    /* analytics must never break the app */
  }
}
