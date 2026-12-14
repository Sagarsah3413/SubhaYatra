import React, { useCallback, useEffect, useRef, useState } from 'react';
import { adminListProviders, adminUpdateProvider } from '../../services/providerService';

const FILTERS = [['pending', 'Waiting'], ['approved', 'Approved'], ['rejected', 'Rejected'], ['', 'All']];

/** Admin: approve or reject provider applications and set the Verified badge. */
export default function ProvidersModeration({ getAuthHeaders }) {
  const [status, setStatus] = useState('pending');
  const [rows, setRows] = useState([]);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(null);
  // The dashboard recreates getAuthHeaders every render; read the latest one without re-running effects.
  const authRef = useRef(getAuthHeaders);
  useEffect(() => { authRef.current = getAuthHeaders; });

  const load = useCallback(async () => {
    const auth = authRef.current();
    if (!auth) return;
    setError(null);
    try {
      setRows(await adminListProviders(auth, status));
    } catch (e) {
      setError(e.message);
    }
  }, [status]);

  useEffect(() => { load(); }, [load]);

  const update = async (id, changes) => {
    const auth = authRef.current();
    if (!auth) return;
    setBusy(id);
    try {
      await adminUpdateProvider(auth, id, changes);
      await load();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-xl font-semibold text-slate-900">Local help applications</h2>
        <div className="flex gap-1 rounded-lg bg-slate-100 p-1">
          {FILTERS.map(([v, label]) => (
            <button key={label} type="button" onClick={() => setStatus(v)}
              className={`rounded-md px-3 py-1.5 text-sm font-medium ${status === v ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600'}`}>
              {label}
            </button>
          ))}
        </div>
      </div>
      <p className="text-sm text-slate-600">
        Verify only after checking the licence number with the Nepal Tourism Board or the Department of Tourism.
      </p>
      {error && <p role="alert" className="rounded-lg bg-red-50 px-4 py-2 text-sm text-red-700">{error}</p>}
      {!rows.length ? (
        <p className="rounded-xl border border-slate-200 bg-white p-6 text-slate-600">Nothing here.</p>
      ) : (
        <ul className="space-y-3">
          {rows.map((p) => (
            <li key={p.id} className="rounded-xl border border-slate-200 bg-white p-5">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <p className="font-semibold text-slate-900">
                    {p.name} <span className="font-normal text-slate-500">({p.kind}{p.is_sample ? ', sample' : ''})</span>
                  </p>
                  <p className="text-sm text-slate-600">{p.districts.join(', ')}; {p.languages || 'languages not given'}</p>
                  <p className="text-sm text-slate-600">
                    Licence: {p.licence_no || 'none given'}. Phone: {p.phone}{p.email ? `, ${p.email}` : ''}. Referrals: {p.referrals}.
                  </p>
                  <p className="text-sm text-slate-500">Status: {p.status}{p.verified ? ', verified' : ''}</p>
                </div>
                <div className="flex flex-wrap gap-2">
                  {p.status !== 'approved' && (
                    <button type="button" disabled={busy === p.id} onClick={() => update(p.id, { status: 'approved' })}
                      className="rounded-lg bg-slate-900 px-3 py-1.5 text-sm font-semibold text-white disabled:opacity-50">Approve</button>
                  )}
                  {p.status !== 'rejected' && (
                    <button type="button" disabled={busy === p.id} onClick={() => update(p.id, { status: 'rejected', verified: false })}
                      className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm font-medium disabled:opacity-50">Reject</button>
                  )}
                  {!p.is_sample && p.licence_no && (
                    <button type="button" disabled={busy === p.id} onClick={() => update(p.id, { verified: !p.verified })}
                      className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm font-medium disabled:opacity-50">
                      {p.verified ? 'Remove Verified' : 'Mark Verified'}
                    </button>
                  )}
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
