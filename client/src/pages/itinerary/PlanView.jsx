import React, { useCallback, useEffect, useState } from 'react';
import {
  FaBus, FaPlane, FaCar, FaWalking, FaTimes, FaSave, FaCopy, FaPrint, FaPen,
  FaSpinner, FaExclamationTriangle, FaHotel, FaUtensils, FaMountain,
} from 'react-icons/fa';
import { formatNpr, addDays, costText, trekLine } from './itineraryEngine';
import { formatCheckedMonth, sourceUrl } from '../../utils/money';
import ConditionsPanel, { LegBadge, LegAlerts } from './ConditionsPanel';
import { legsByDay } from './conditions';
import itineraryService from '../../services/itineraryService';

const KIND_LABEL = {
  transfer: 'Travel day',
  arrival: 'Arrival',
  explore: null,
  trek: 'Trek',
  acclimatise: 'Acclimatisation',
  buffer: 'Spare day',
  return: 'Going home',
};

const ModeIcon = ({ mode = '' }) => {
  const m = mode.toLowerCase();
  if (m.includes('flight')) return <FaPlane aria-hidden />;
  if (m.includes('taxi')) return <FaCar aria-hidden />;
  if (m.includes('trek')) return <FaWalking aria-hidden />;
  return <FaBus aria-hidden />;
};

const hours = (h) => (h < 1 ? `${Math.round(h * 60)} min` : `${h} h`);

const fmtDate = (iso) => new Date(`${iso}T00:00:00Z`).toLocaleDateString('en-GB', {
  weekday: 'short', day: 'numeric', month: 'short', timeZone: 'UTC',
});

/** The route stop a day belongs to (index into plan.route), or -1 for days between stops. */
const stopOf = (stops, d) => stops.findIndex((s) => (s.trek
  ? d.trek?.id === s.trek
  : !d.trek && s.id != null && d.place?.id === s.id));

/** Transfer legs: legs[i] leads into stop i, legs[stops.length] is the way home. */
const routeLegs = (plan) => {
  const stops = plan.route || [];
  const legs = [];
  let cur = -1;
  let pending = null;
  (plan.dailyPlan || []).forEach((d) => {
    const k = stopOf(stops, d);
    if (k !== -1 && k !== cur) {
      legs[k] = pending || d.transfer || null;
      pending = null;
      cur = k;
    } else if (k === -1 && d.transfer && !pending) {
      pending = d.transfer;
    }
  });
  legs[stops.length] = pending;
  return legs;
};

function RouteStrip({ plan, onRemoveStop, busy }) {
  const legs = routeLegs(plan);
  const stops = plan.route || [];
  const Leg = ({ leg }) => (
    <li className="flex shrink-0 flex-col items-center px-1 text-[12px] text-surface-600 dark:text-slate-400" aria-label={`${leg.mode}, about ${hours(leg.hours)}`}>
      <span className="flex items-center gap-1.5 whitespace-nowrap"><ModeIcon mode={leg.mode} /> {hours(leg.hours)}</span>
      <span aria-hidden className="mt-1 h-px w-16 border-t-2 border-dashed border-surface-400 dark:border-navy-600 sm:w-24" />
    </li>
  );
  const Stop = ({ name, sub, onRemove }) => (
    <li className="flex shrink-0 items-center gap-1 rounded-full border border-navy-200 bg-white py-1.5 pl-3.5 pr-1.5 dark:border-navy-700 dark:bg-navy-800">
      <span className="flex flex-col leading-tight">
        <span className="text-[14px] font-semibold text-navy-900 dark:text-white">{name}</span>
        {sub && <span className="text-[12px] text-surface-600 dark:text-slate-400">{sub}</span>}
      </span>
      {onRemove ? (
        <button type="button" onClick={onRemove} disabled={busy} aria-label={`Remove ${name} and re-plan`}
          className="ml-1 grid h-7 w-7 place-items-center rounded-full text-surface-500 hover:bg-crimson-50 hover:text-crimson-600 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-crimson-400 disabled:opacity-40 dark:hover:bg-navy-700">
          <FaTimes className="text-[11px]" />
        </button>
      ) : <span className="w-2" />}
    </li>
  );

  return (
    <nav aria-label="Route" className="-mx-6 overflow-x-auto px-6 pb-2">
      <ol className="flex items-center gap-1">
        <Stop name={plan.start.name} sub="start" />
        {stops.map((s, i) => (
          <React.Fragment key={`${s.trek || s.id}-${i}`}>
            {legs[i] && <Leg leg={legs[i]} />}
            <Stop name={s.name} sub={`${s.nights} ${s.nights === 1 ? 'day' : 'days'}${s.trek ? ' trek' : ''}`}
              onRemove={stops.length > 1 ? () => onRemoveStop(s) : null} />
          </React.Fragment>
        ))}
        {legs[stops.length] && <Leg leg={legs[stops.length]} />}
        <Stop name={plan.start.name} sub="end" />
      </ol>
    </nav>
  );
}

function DayCard({ day, date, leg }) {
  const kind = KIND_LABEL[day.kind];
  const t = day.transfer;
  const trek = trekLine(day);
  return (
    <li className="relative pl-10">
      <span aria-hidden className="absolute left-0 top-0 grid h-7 w-7 place-items-center rounded-full bg-navy-600 text-[13px] font-semibold text-white">
        {day.day}
      </span>
      <div className="rounded-xl border border-surface-200 bg-white p-5 dark:border-navy-700 dark:bg-navy-800">
        <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
          <h3 className="text-[17px] font-semibold text-navy-900 dark:text-white">
            <span className="sr-only">Day {day.day}: </span>{day.title}
          </h3>
          <span className="text-[13px] text-surface-600 dark:text-slate-400">
            {[date && fmtDate(date), kind].filter(Boolean).join(', ')}
          </span>
        </div>

        {t && (
          <div className="mt-3 rounded-lg bg-navy-50 px-3.5 py-2.5 text-[14px] text-navy-900 dark:bg-navy-900 dark:text-slate-200">
            <p className="flex flex-wrap items-center gap-x-2 font-medium">
              <ModeIcon mode={t.mode} />
              <span><span className="first-letter:uppercase inline-block">{t.mode}</span>, about {hours(t.hours)}</span>
              {t.km && !t.mode.includes('flight') ? <span className="font-normal text-surface-600 dark:text-slate-400">({t.km} km by road)</span> : null}
            </p>
            {t.alt_mode && t.alt_hours ? (
              <p className="mt-0.5 text-surface-600 dark:text-slate-400">Or by {t.alt_mode}: about {hours(t.alt_hours)}</p>
            ) : null}
            {t.note && <p className="mt-1 text-[13px] text-surface-600 dark:text-slate-400">{t.note}</p>}
            {leg && (
              <div className="mt-2 border-t border-navy-100 pt-2 dark:border-navy-700">
                <LegBadge leg={leg} />
                <LegAlerts leg={leg} />
              </div>
            )}
          </div>
        )}

        {trek && (
          <p className="mt-3 flex items-center gap-2 text-[14px] font-medium text-navy-900 dark:text-slate-200">
            <FaMountain aria-hidden className="text-surface-500" /> {trek}
          </p>
        )}

        {day.activities?.length > 0 && (
          <ul className="mt-3 list-disc space-y-1 pl-5 text-[15px] text-surface-700 marker:text-amber-500 dark:text-slate-300">
            {day.activities.map((a, i) => <li key={i} className="first-letter:uppercase">{a}</li>)}
          </ul>
        )}

        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-surface-200 pt-3 text-[13px] text-surface-600 dark:border-navy-700 dark:text-slate-400">
          <div className="flex flex-wrap gap-x-5 gap-y-1">
            {day.stay && <span className="flex items-center gap-1.5"><FaHotel aria-hidden /> {day.stay.name}</span>}
            {day.eat && <span className="flex items-center gap-1.5"><FaUtensils aria-hidden /> {day.eat.name}</span>}
          </div>
          <span className="font-medium text-navy-900 dark:text-white">{costText(day.cost_range, day.cost)} <span className="font-normal text-surface-600 dark:text-slate-400">per person</span></span>
        </div>
      </div>
    </li>
  );
}

function Panel({ title, children }) {
  return (
    <section className="rounded-xl border border-surface-200 bg-white p-5 dark:border-navy-700 dark:bg-navy-800">
      <h3 className="text-[16px] font-semibold text-navy-900 dark:text-white">{title}</h3>
      <div className="mt-3">{children}</div>
    </section>
  );
}

/** Live conditions for the plan on screen; re-checked when the plan or dates change. */
function useConditions(plan, startDate) {
  const [state, setState] = useState({ result: null, loading: true, error: false });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let live = true;
    setState((s) => ({ ...s, loading: true, error: false }));
    itineraryService.checkConditions(plan, startDate)
      .then((result) => live && setState({ result, loading: false, error: false }))
      .catch(() => live && setState({ result: null, loading: false, error: true }));
    return () => { live = false; };
  }, [plan, startDate, attempt]);
  const retry = useCallback(() => setAttempt((n) => n + 1), []);
  return { ...state, retry };
}

export default function PlanView({ plan, startDate, onRemoveStop, onEdit, onSave, onCopy, isSaving, isPlanning }) {
  const conditions = useConditions(plan, startDate);
  const legs = legsByDay(conditions.result);
  const c = plan.costs;
  const travellers = plan.inputs?.travellers || 1;
  const r = c.range || {};
  const rows = [
    ['Stay', 'stay'], ['Food', 'food'], ['Local transport and sights', 'local'],
    ['Travel between places', 'transport'], ['Guide and porter', 'guide'], ['Permits and park fees', 'permits'],
  ].filter(([, k]) => k !== 'guide' || (r.guide ? r.guide[1] > 0 : c.guide > 0))
    .map(([label, k]) => [label, costText(r[k], c[k])]);
  const guided = (plan.treks || []).filter((tk) => tk.guide_included);
  const checked = formatCheckedMonth(c.checked);

  return (
    <div className="space-y-8">
      <header className="space-y-3">
        <h2 className="text-2xl font-semibold text-navy-900 dark:text-white sm:text-3xl">{plan.title}</h2>
        <p className="text-[16px] text-surface-600 dark:text-slate-400">{plan.summary}</p>
        <div className="flex flex-wrap gap-2 pt-1 print:hidden">
          <button type="button" onClick={onSave} disabled={isSaving}
            className="inline-flex items-center gap-2 rounded-lg bg-crimson-600 px-4 py-2.5 text-[14px] font-semibold text-white hover:bg-crimson-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-crimson-400 focus-visible:ring-offset-2 disabled:opacity-50">
            {isSaving ? <FaSpinner className="animate-spin" /> : <FaSave />} {isSaving ? 'Saving…' : 'Save trip'}
          </button>
          {[[FaPen, 'Change details', onEdit], [FaCopy, 'Copy as text', onCopy], [FaPrint, 'Print', () => window.print()]].map(([icon, text, fn]) => (
            <button key={text} type="button" onClick={fn}
              className="inline-flex items-center gap-2 rounded-lg border border-surface-300 px-4 py-2.5 text-[14px] font-medium text-navy-900 hover:bg-surface-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-navy-500 dark:border-navy-700 dark:text-white dark:hover:bg-navy-800">
              {React.createElement(icon, { 'aria-hidden': true })} {text}
            </button>
          ))}
        </div>
      </header>

      <RouteStrip plan={plan} onRemoveStop={onRemoveStop} busy={isPlanning} />

      <ConditionsPanel result={conditions.result} loading={conditions.loading}
        error={conditions.error} onRetry={conditions.retry} />

      {guided.length > 0 && (
        <div role="note" className="rounded-xl border border-navy-200 bg-navy-50 p-4 text-[15px] text-navy-900 dark:border-navy-700 dark:bg-navy-900 dark:text-slate-200">
          <p className="font-semibold">Licensed guide included on {guided.map((g) => g.name).join(' and ')}</p>
          <p className="mt-1 text-[14px] text-surface-700 dark:text-slate-300">
            Since April 2023, foreign and SAARC trekkers must walk with a licensed guide in national parks and
            conservation areas. The Everest (Khumbu) region is the exception. Nepali citizens can trek without one.
          </p>
        </div>
      )}

      {plan.warnings?.length > 0 && (
        <div role="note" className="rounded-xl border border-amber-300 bg-amber-50 p-4 text-[15px] text-amber-700 dark:border-amber-600/50 dark:bg-amber-500/10 dark:text-amber-200">
          <p className="flex items-center gap-2 font-semibold"><FaExclamationTriangle aria-hidden /> Check before you go</p>
          <ul className="mt-2 list-disc space-y-1 pl-6">
            {plan.warnings.map((w) => <li key={w}>{w}</li>)}
          </ul>
        </div>
      )}

      <div className={`grid gap-8 lg:grid-cols-[minmax(0,1fr)_20rem] ${isPlanning ? 'opacity-60' : ''}`} aria-busy={isPlanning}>
        <ol className="space-y-4" aria-label="Day by day">
          {plan.dailyPlan.map((d, i) => (
            <DayCard key={d.day} day={d} leg={legs[d.day]} date={startDate ? addDays(startDate, i) : null} />
          ))}
        </ol>

        <aside className="space-y-4 lg:sticky lg:top-24 lg:self-start">
          <Panel title="Estimated cost">
            <dl className="space-y-1.5 text-[14px]">
              {rows.map(([k, v]) => (
                <div key={k} className="flex justify-between gap-3">
                  <dt className="text-surface-600 dark:text-slate-400">{k}</dt>
                  <dd className="text-right tabular-nums text-navy-900 dark:text-white">{v}</dd>
                </div>
              ))}
              <div className="flex justify-between gap-3 border-t border-surface-200 pt-2 font-semibold dark:border-navy-700">
                <dt>Per person</dt><dd className="text-right tabular-nums">{costText(r.per_person, c.per_person)}</dd>
              </div>
              {travellers > 1 && (
                <div className="flex justify-between gap-3 font-semibold">
                  <dt>For {travellers} people</dt><dd className="text-right tabular-nums">{costText(r.total, c.total)}</dd>
                </div>
              )}
            </dl>
            {c.range ? (
              <div className="mt-3 space-y-2 text-[12px] text-surface-600 dark:text-slate-400">
                <p>
                  Typical price ranges{checked ? `, checked ${checked}` : ''}. 1 USD = NPR {c.usd_npr}.
                  Foreigners pay domestic flights in USD.
                </p>
                {c.low_confidence && (
                  <p>Some figures are rough estimates where no published price was found.</p>
                )}
                {c.includes?.length > 0 && <p><span className="font-medium">Includes:</span> {c.includes.join(', ')}.</p>}
                {c.excludes?.length > 0 && <p><span className="font-medium">Not included:</span> {c.excludes.join(', ')}.</p>}
                {c.sources?.length > 0 && (
                  <details>
                    <summary className="cursor-pointer font-medium text-navy-700 dark:text-slate-300">Sources</summary>
                    <ul className="mt-1.5 list-disc space-y-1 pl-4">
                      {c.sources.map((s) => (
                        <li key={s.id}>
                          {sourceUrl(s) ? (
                            <a href={s.url} target="_blank" rel="noreferrer" className="underline underline-offset-2">{s.title}</a>
                          ) : 'SubhaYatra estimate where no published price was found'}
                        </li>
                      ))}
                    </ul>
                  </details>
                )}
              </div>
            ) : (
              <p className="mt-3 text-[12px] text-surface-600 dark:text-slate-400">
                Estimate from an older plan. Plan the trip again to see price ranges with sources.
              </p>
            )}
          </Panel>

          <Panel title="Permits">
            {plan.permits?.length ? (
              <ul className="space-y-3 text-[14px]">
                {plan.permits.map((p) => (
                  <li key={p.code}>
                    <p className="flex justify-between gap-3 font-medium text-navy-900 dark:text-white">
                      <span>{p.name}</span><span className="shrink-0 tabular-nums">{formatNpr(p.fee_npr)}</span>
                    </p>
                    <p className="text-[13px] text-surface-600 dark:text-slate-400">
                      {p.note}{p.confidence === 'low' ? ' Fee is a rough estimate: confirm with the agency.' : ''}
                    </p>
                  </li>
                ))}
                <li className="text-[12px] text-surface-600 dark:text-slate-400">Per person. Fees change; confirm with the Nepal Tourism Board before you travel.</li>
              </ul>
            ) : (
              <p className="text-[14px] text-surface-600 dark:text-slate-400">No trekking or park permits needed for this route.</p>
            )}
          </Panel>

          <Panel title="Good to know">
            <ul className="list-disc space-y-1.5 pl-5 text-[14px] text-surface-700 marker:text-amber-500 dark:text-slate-300">
              {plan.tips.map((t) => <li key={t}>{t}</li>)}
            </ul>
          </Panel>
        </aside>
      </div>
    </div>
  );
}
