/**
 * Local help directory: guides, porters and agencies (backend: routes/providers.py).
 *
 *   GET  /api/providers?district=&kind=   approved listings, no contact details
 *   POST /api/providers                   apply (signed in)
 *   POST /api/providers/<id>/contact      reveal contact details; records a referral
 */
import { API_URL } from '../config/api';

const parse = async (response) => {
  if (!response.ok) {
    let message = `HTTP error! status: ${response.status}`;
    try {
      const body = await response.json();
      if (body?.error) message = body.error;
    } catch { /* non-JSON body */ }
    const err = new Error(message);
    err.status = response.status;
    throw err;
  }
  return response.json();
};

export const listProviders = async ({ district = '', kind = '' } = {}) => {
  const qs = new URLSearchParams();
  if (district) qs.set('district', district);
  if (kind) qs.set('kind', kind);
  const r = await fetch(`${API_URL}/api/providers?${qs}`);
  return (await parse(r)).providers;
};

export const revealContact = async (id, tripToken) => {
  const r = await fetch(`${API_URL}/api/providers/${id}/contact`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(tripToken ? { trip_token: tripToken } : {}),
  });
  return parse(r);
};

export const applyAsProvider = async (clerkId, payload) => {
  const r = await fetch(`${API_URL}/api/providers`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...(clerkId ? { 'X-Clerk-User-Id': clerkId } : {}) },
    body: JSON.stringify(payload),
  });
  return parse(r);
};

export const adminListProviders = async (authHeaders, status = '') => {
  const r = await fetch(`${API_URL}/api/admin/providers${status ? `?status=${status}` : ''}`, authHeaders);
  return (await parse(r)).providers;
};

export const adminUpdateProvider = async (authHeaders, id, changes) => {
  const r = await fetch(`${API_URL}/api/admin/providers/${id}`, {
    method: 'PATCH',
    headers: { ...(authHeaders?.headers || {}), 'Content-Type': 'application/json' },
    body: JSON.stringify(changes),
  });
  return parse(r);
};

/** Districts travellers most often need help in, for the filter suggestions. */
export const COMMON_DISTRICTS = [
  'kathmandu', 'kaski', 'solukhumbu', 'mustang', 'chitwan', 'manang', 'lamjung', 'rasuwa',
  'gorkha', 'myagdi', 'taplejung', 'dolpa', 'humla', 'mugu', 'rupandehi', 'ilam', 'sindhupalchok',
];
