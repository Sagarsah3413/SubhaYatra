import React from 'react';
import { FaRoad, FaExclamationTriangle, FaCheckCircle, FaQuestionCircle, FaSpinner, FaExternalLinkAlt } from 'react-icons/fa';
import { verdictCopy, ageText } from './conditions';

const TONE = {
  crimson: 'border-crimson-500 bg-crimson-50 text-crimson-700 dark:bg-crimson-700/20 dark:text-crimson-100',
  amber: 'border-amber-500 bg-amber-50 text-amber-700 dark:bg-amber-500/10 dark:text-amber-200',
  green: 'border-green-500 bg-white text-navy-900 dark:bg-navy-800 dark:text-white',
  neutral: 'border-surface-400 bg-surface-50 text-navy-900 dark:bg-navy-800 dark:text-white',
};

const ICON = { crimson: FaRoad, amber: FaExclamationTriangle, green: FaCheckCircle, neutral: FaQuestionCircle };

const host = (url) => {
  try { return new URL(url).hostname.replace(/^www\./, ''); } catch { return 'source'; }
};

const since = (iso) => {
  const h = Math.max(0, Math.round((Date.now() - new Date(`${iso}Z`).getTime()) / 3600000));
  return h < 1 ? 'under an hour ago' : h < 48 ? `${h} h ago` : `${Math.round(h / 24)} days ago`;
};

/** Small verdict pill for a day card. */
export function LegBadge({ leg }) {
  if (!leg) return null;
  const { label, tone } = verdictCopy(leg.verdict);
  const cls = {
    crimson: 'bg-crimson-600 text-white',
    amber: 'bg-amber-100 text-amber-700 dark:bg-amber-500/20 dark:text-amber-200',
    green: 'bg-surface-100 text-surface-600 dark:bg-navy-700 dark:text-slate-300',
    neutral: 'border border-surface-300 text-surface-600 dark:border-navy-600 dark:text-slate-300',
  }[tone];
  return <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-[12px] font-semibold ${cls}`}>{label}</span>;
}

/** Notes and source links for one leg, shown inside its day card. */
export function LegAlerts({ leg }) {
  if (!leg?.alerts?.length) return null;
  // Several sentences of one article often say the same thing: show it once.
  const seen = new Set();
  const unique = leg.alerts.filter((a) => {
    const k = `${a.note}|${a.section || ''}|${a.url}`;
    if (seen.has(k)) return false;
    seen.add(k);
    return true;
  });
  return (
    <ul className="mt-2 space-y-1.5 text-[13px]">
      {unique.slice(0, 3).map((a) => (
        <li key={`${a.id}-${a.url}`} className="text-surface-700 dark:text-slate-300">
          <span className="inline-block font-medium first-letter:uppercase">{a.note}</span>
          {a.section ? ` at ${a.section}` : ''}.{' '}
          <a href={a.url} target="_blank" rel="noopener noreferrer"
            className="inline-flex items-center gap-1 text-navy-600 underline-offset-2 hover:underline dark:text-navy-300">
            {host(a.url)}, {since(a.published_at)} <FaExternalLinkAlt aria-hidden className="text-[10px]" />
          </a>
        </li>
      ))}
    </ul>
  );
}

/**
 * Whole-trip summary: one verdict, what to do about it, and how fresh the data is.
 * `result` is the POST /api/conditions/check response.
 */
export default function ConditionsPanel({ result, loading, error, onRetry }) {
  if (loading) {
    return (
      <p className="flex items-center gap-2 rounded-xl border border-surface-200 bg-white px-5 py-4 text-[15px] text-surface-600 dark:border-navy-700 dark:bg-navy-800 dark:text-slate-400">
        <FaSpinner className="animate-spin" aria-hidden /> Checking roads, weather and flights on your route…
      </p>
    );
  }
  if (error) {
    return (
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-surface-200 bg-white px-5 py-4 text-[15px] dark:border-navy-700 dark:bg-navy-800">
        <p className="text-surface-600 dark:text-slate-400">Live road conditions did not load. The plan itself is fine.</p>
        {onRetry && (
          <button type="button" onClick={onRetry}
            className="rounded-lg border border-surface-300 px-3.5 py-1.5 text-[14px] font-medium hover:bg-surface-100 dark:border-navy-700 dark:hover:bg-navy-700">
            Check again
          </button>
        )}
      </div>
    );
  }
  if (!result) return null;

  const { label, tone } = verdictCopy(result.verdict);
  const Icon = ICON[tone];
  const flights = (result.legs || []).filter((l) => l.flight && l.flight.level !== 'unknown');

  return (
    <section aria-label="Live conditions" className={`rounded-xl border-l-4 border-y border-r border-y-surface-200 border-r-surface-200 px-5 py-4 dark:border-y-navy-700 dark:border-r-navy-700 ${TONE[tone]}`}>
      <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
        <h3 className="flex items-center gap-2 text-[17px] font-semibold"><Icon aria-hidden /> {label}</h3>
        <p className="text-[13px] opacity-80">{ageText(result.data_age_minutes)}. Sources: news reports, BIPAD, Open-Meteo.</p>
      </div>

      {result.suggestions?.length > 0 ? (
        <ul className="mt-2 list-disc space-y-1 pl-5 text-[15px]">
          {result.suggestions.map((s) => <li key={s}>{s}</li>)}
        </ul>
      ) : result.verdict === 'unknown' ? (
        <p className="mt-1.5 text-[15px] text-surface-600 dark:text-slate-400">
          Road reports are out of date right now, so we cannot say whether your roads are open. Check again
          later, or ask your bus operator or hotel before you set off.
        </p>
      ) : (
        <p className="mt-1.5 text-[15px] text-surface-600 dark:text-slate-400">
          No blockages, closures or landslides are reported on your roads right now. Conditions change fast in
          the monsoon, so check again the day before you travel.
        </p>
      )}

      {flights.length > 0 && (
        <p className="mt-2 text-[14px]">
          {flights.map((l) => `Day ${l.day} flight to ${l.flight.airstrip}: ${l.flight.level} risk`).join('; ')}.
        </p>
      )}

      {result.forecast_from && (
        <p className="mt-2 text-[13px] opacity-80">
          {result.forecast_partial ? 'Forecasts for the later days of your trip appear from ' : 'Weather and flight forecasts for your dates appear from '}{new Date(`${result.forecast_from}T00:00:00Z`)
            .toLocaleDateString('en-GB', { day: 'numeric', month: 'long', timeZone: 'UTC' })}.
        </p>
      )}
    </section>
  );
}
