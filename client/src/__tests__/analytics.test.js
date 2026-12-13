// @vitest-environment jsdom
import { describe, expect, it, vi } from 'vitest';

describe('analytics', () => {
  it('is a safe no-op when VITE_PLAUSIBLE_DOMAIN is unset', async () => {
    const { initAnalytics, track } = await import('../services/analytics');
    initAnalytics();
    expect(document.querySelector('script[data-domain]')).toBeNull();
    expect(() => track('trip_starter_submit', { month: 10 })).not.toThrow();
  });

  it('forwards events to Plausible when configured', async () => {
    vi.resetModules();
    vi.stubEnv('VITE_PLAUSIBLE_DOMAIN', 'example.com');
    const { initAnalytics, track } = await import('../services/analytics');
    initAnalytics();
    expect(document.querySelector('script[data-domain="example.com"]')).not.toBeNull();
    const spy = vi.fn();
    window.plausible = spy;
    track('wishlist_add', { place_id: 7 });
    expect(spy).toHaveBeenCalledWith('wishlist_add', { props: { place_id: 7 } });
    vi.unstubAllEnvs();
  });
});
