import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { FaSpinner, FaTrash, FaSuitcase } from 'react-icons/fa';

const box = 'rounded-xl border border-surface-200 bg-white p-6 dark:border-navy-700 dark:bg-navy-800';

const dateRange = (trip) => {
  if (!trip.start_date) return null;
  const f = (s) => new Date(s).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' });
  return trip.end_date ? `${f(trip.start_date)} to ${f(trip.end_date)}` : f(trip.start_date);
};

/** Group saved item rows back into days. */
const byDay = (items) => {
  const days = new Map();
  [...items].sort((a, b) => (a.order_index ?? 0) - (b.order_index ?? 0)).forEach((it) => {
    const k = it.day_number ?? 0;
    if (!days.has(k)) days.set(k, { day: k, place: it.place_name, stay: it.notes, acts: [] });
    if (it.activity) days.get(k).acts.push(it.activity);
  });
  return [...days.values()];
};

export default function SavedTrips({ signedIn, trips, loading, error, onRetry, onDelete, deletingId }) {
  const [open, setOpen] = useState(null);

  if (!signedIn) {
    return <div className={`${box} max-w-xl`}><h2 className="text-lg font-semibold">Sign in to see your saved trips</h2>
      <p className="mt-1 text-surface-600 dark:text-slate-400">Plan a trip, then sign in and save it. It will appear here.</p></div>;
  }
  if (loading) {
    return <p className="flex items-center gap-2 text-surface-600 dark:text-slate-400"><FaSpinner className="animate-spin" /> Loading your saved trips…</p>;
  }
  if (error) {
    return <div className={`${box} max-w-xl`}><p>{error}</p>
      <button type="button" onClick={onRetry} className="mt-4 rounded-lg bg-navy-600 px-4 py-2 text-[14px] font-semibold text-white hover:bg-navy-500">Try again</button></div>;
  }
  if (!trips.length) {
    return <div className={`${box} max-w-xl`}><h2 className="text-lg font-semibold">No saved trips yet</h2>
      <p className="mt-1 text-surface-600 dark:text-slate-400">Plan a trip and choose Save trip to keep it here.</p></div>;
  }

  return (
    <ul className="max-w-3xl space-y-4">
      {trips.map((trip) => {
        const items = Array.isArray(trip.items) ? trip.items : [];
        const days = byDay(items);
        const isOpen = open === trip.id;
        const when = dateRange(trip);
        return (
          <li key={trip.id} className={box}>
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div className="min-w-0 flex-1">
                <h2 className="text-lg font-semibold text-navy-900 dark:text-white">{trip.title}</h2>
                {trip.description && <p className="mt-1 text-[15px] text-surface-600 dark:text-slate-400">{trip.description}</p>}
                <p className="mt-2 text-[13px] text-surface-600 dark:text-slate-400">
                  {[when, days.length ? `${days.length} days` : null, trip.total_budget].filter(Boolean).join(', ')}
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                {trip.plan && trip.share_token && (
                  <Link to={`/trip/${trip.share_token}`}
                    className="inline-flex items-center gap-2 rounded-lg bg-navy-600 px-3.5 py-2 text-[14px] font-semibold text-white hover:bg-navy-500 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-navy-400 focus-visible:ring-offset-2">
                    <FaSuitcase aria-hidden /> Trip pack
                  </Link>
                )}
                {days.length > 0 && (
                  <button type="button" aria-expanded={isOpen} onClick={() => setOpen(isOpen ? null : trip.id)}
                    className="rounded-lg border border-surface-300 px-3.5 py-2 text-[14px] font-medium hover:bg-surface-100 dark:border-navy-700 dark:hover:bg-navy-700">
                    {isOpen ? 'Hide days' : 'Show days'}
                  </button>
                )}
                <button type="button" onClick={() => onDelete(trip.id)} disabled={deletingId === trip.id}
                  className="inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-[14px] font-medium text-crimson-600 hover:bg-crimson-50 disabled:opacity-50 dark:text-crimson-400 dark:hover:bg-navy-700">
                  {deletingId === trip.id ? <FaSpinner className="animate-spin" /> : <FaTrash aria-hidden />} Delete
                </button>
              </div>
            </div>
            {isOpen && (
              <ol className="mt-5 space-y-3 border-t border-surface-200 pt-4 dark:border-navy-700">
                {days.map((d) => (
                  <li key={d.day} className="text-[14px]">
                    <p className="font-semibold capitalize text-navy-900 dark:text-white">Day {d.day}: {d.place}</p>
                    <ul className="list-disc pl-5 text-surface-700 dark:text-slate-300">
                      {d.acts.map((a, i) => <li key={i}>{a}</li>)}
                    </ul>
                    {d.stay && <p className="text-[13px] text-surface-600 dark:text-slate-400">Stay: {d.stay}</p>}
                  </li>
                ))}
              </ol>
            )}
          </li>
        );
      })}
    </ul>
  );
}
