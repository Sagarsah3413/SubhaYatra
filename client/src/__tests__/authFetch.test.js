// @vitest-environment jsdom
import { beforeEach, describe, expect, it, vi } from 'vitest';

vi.mock('../config/api', () => ({ API_URL: 'http://api.test' }));

const seen = [];

beforeEach(() => {
  seen.length = 0;
});

async function setup() {
  window.fetch = vi.fn(async (input, init) => {
    seen.push({ url: typeof input === 'string' ? input : input.url, headers: new Headers(init?.headers) });
    return new Response('{}');
  });
  window.Clerk = { session: { getToken: vi.fn(async () => 'clerk-jwt') } };
  const mod = await import('../services/authFetch');
  mod.installAuthFetch();
}

describe('installAuthFetch', async () => {
  await setup();

  it('attaches the Clerk token to API requests', async () => {
    await window.fetch('http://api.test/api/itineraries');
    expect(seen[0].headers.get('Authorization')).toBe('Bearer clerk-jwt');
  });

  it('does not leak the token to third-party origins', async () => {
    await window.fetch('https://api.openweathermap.org/data');
    expect(seen[0].headers.get('Authorization')).toBeNull();
  });

  it('never replaces an explicit Authorization header (admin JWT)', async () => {
    await window.fetch('http://api.test/api/admin/stats', {
      headers: { Authorization: 'Bearer admin-jwt' },
    });
    expect(seen[0].headers.get('Authorization')).toBe('Bearer admin-jwt');
  });

  it('sends requests unchanged when signed out', async () => {
    window.Clerk.session = null;
    await window.fetch('http://api.test/api/places');
    expect(seen[0].headers.get('Authorization')).toBeNull();
  });
});
