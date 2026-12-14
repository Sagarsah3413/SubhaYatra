import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  FaPrint, FaDownload, FaSpinner, FaPhoneAlt, FaBus, FaPlane, FaCheck,
} from 'react-icons/fa';
import Seo from '../components/Seo';
import itineraryService from '../services/itineraryService';
import { API_URL } from '../config/api';
import ConditionsPanel, { LegBadge, LegAlerts } from './itinerary/ConditionsPanel';
import { legsByDay } from './itinerary/conditions';
import { addDays, costText, formatNpr, trekLine } from './itinerary/itineraryEngine';

const fmtDate = (iso) => new Date(`${iso}T00:00:00Z`).toLocaleDateString('en-GB', {
  weekday: 'short', day: 'numeric', month: 'short', timeZone: 'UTC',
});
const hours = (h) => (h < 1 ? `${Math.round(h * 60)} min` : `${h} h`);

/** Packing checklist ticks survive reloads and offline use. */
function usePacked(token) {
  const key = `subhayatra:packed:${token}`;
  const [packed, setPacked] = useState(() => {
    try { return JSON.parse(localStorage.getItem(key) || '[]'); } catch { return []; }
  });
  const toggle = (item) => setPacked((cur) => {
    const next = cur.includes(item) ? cur.filter((x) => x !== item) : [...cur, item];
    try { localStorage.setItem(key, JSON.stringify(next)); } catch { /* private mode */ }
    return next;
  });
  return [packed, toggle];
}

/** Ask the service worker to keep this page, its data and the app files. */
async function saveOffline(apiUrl) {
  const sw = navigator.serviceWorker?.controller;
  if (!sw) return { ok: false, reason: 'unsupported' };
  const assets = performance.getEntriesByType('resource')
    .map((e) => e.name)
    .filter((u) => u.startsWith(window.location.origin) && /\/assets\//.test(u));
  const urls = [window.location.href, '/index.html', apiUrl, ...new Set(assets)];
  return new Promise((resolve) => {
    const channel = new MessageChannel();
    const timer = setTimeout(() => resolve({ ok: false, reason: 'timeout' }), 20000);
    channel.port1.onmessage = (e) => {
      clearTimeout(timer);
      resolve({ ok: e.data.saved >= 2, saved: e.data.saved, total: e.data.total });
    };
    sw.postMessage({ type: 'CACHE_TRIP', urls }, [channel.port2]);
  });
}

function Section({ title, children, className = '' }) {
  return (
    <section className={`break-inside-avoid ${className}`}>
      <h2 className="border-b border-surface-300 pb-1.5 text-[15px] font-semibold text-navy-900 dark:border-navy-700 dark:text-white">{title}</h2>
      <div className="mt-3">{children}</div>
    </section>
  );
}

export default function TripPack() {
  const { token } = useParams();
  const [pack, setPack] = useState(null);
  const [status, setStatus] = useState('loading'); // loading | ready | missing | offline
  const [saveState, setSaveState] = useState(null);
  const [packed, toggle] = usePacked(token);
  const apiUrl = `${API_URL}/api/trips/${encodeURIComponent(token)}`;

  useEffect(() => {
    let live = true;
    itineraryService.getTripPack(token)
      .then((data) => { if (live) { setPack(data); setStatus('ready'); } })
      .catch((e) => { if (live) setStatus(/404|not found/i.test(e.message) ? 'missing' : 'offline'); });
    return () => { live = false; };
  }, [token]);

  const onSave = async () => {
    setSaveState('saving');
    const r = await saveOffline(apiUrl);
    setSaveState(r.ok ? 'saved' : r.reason === 'unsupported' ? 'unsupported' : 'failed');
  };

  if (status === 'loading') {
    return <p className="flex min-h-screen items-center justify-center gap-2 text-surface-600"><FaSpinner className="animate-spin" /> Opening your trip pack…</p>;
  }
  if (status !== 'ready') {
    return (
      <main className="mx-auto max-w-xl px-6 py-24">
        <Seo title="Trip pack" description="A SubhaYatra trip pack." noindex />
        <h1 className="text-2xl font-semibold text-navy-900">
          {status === 'missing' ? 'This trip pack does not exist' : 'This trip pack is not available offline'}
        </h1>
        <p className="mt-2 text-surface-600">
          {status === 'missing'
            ? 'The link may be mistyped, or the owner made a new link. Ask them to send it again.'
            : 'You are offline and this pack was not saved on this device. Connect once and choose Save for offline.'}
        </p>
        <Link to="/itinerary" className="mt-6 inline-block font-semibold text-navy-600 underline">Plan your own trip</Link>
      </main>
    );
  }

  const { plan } = pack;
  const legs = legsByDay(pack.conditions);
  const days = plan.dailyPlan || [];
  // Help is most needed at the remotest stop: the last route place outside the start city.
  const helpDistrict = [...(plan.route || [])].reverse().find((p) => p.district)?.district || '';

  return (
    <div className="min-h-screen bg-surface-50 text-gray-900 print:bg-white dark:bg-navy-900 dark:text-white">
      <Seo title={`${pack.title}: trip pack`} description="Route, permits, packing list and emergency numbers." noindex />
      <style>{`@media print { @page { margin: 14mm; } a[href^="http"]::after { content: ""; } }`}</style>

      <header className="border-b border-surface-200 bg-white print:border-0 dark:border-navy-700 dark:bg-navy-800">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-3 px-6 py-3">
          <Link to="/" className="text-[15px] font-semibold text-navy-900 dark:text-white">SubhaYatra</Link>
          <div className="flex gap-2 print:hidden">
            <button type="button" onClick={onSave} disabled={saveState === 'saving'}
              className="inline-flex items-center gap-2 rounded-lg bg-navy-600 px-3.5 py-2 text-[14px] font-semibold text-white hover:bg-navy-500 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-navy-400 focus-visible:ring-offset-2 disabled:opacity-60">
              {saveState === 'saving' ? <FaSpinner className="animate-spin" aria-hidden />
                : saveState === 'saved' ? <FaCheck aria-hidden /> : <FaDownload aria-hidden />}
              {saveState === 'saved' ? 'Saved for offline' : 'Save for offline'}
            </button>
            <button type="button" onClick={() => window.print()}
              className="inline-flex items-center gap-2 rounded-lg border border-surface-300 px-3.5 py-2 text-[14px] font-medium hover:bg-surface-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-navy-500 dark:border-navy-700 dark:hover:bg-navy-700">
              <FaPrint aria-hidden /> Print
            </button>
          </div>
        </div>
        {saveState && saveState !== 'saving' && saveState !== 'saved' && (
          <p role="status" className="mx-auto max-w-5xl px-6 pb-3 text-[13px] text-surface-600 print:hidden dark:text-slate-400">
            {saveState === 'unsupported'
              ? 'Offline saving needs the installed site (it is off in local development). Print or save as PDF instead.'
              : 'Saving did not finish. Check your connection and try again.'}
          </p>
        )}
        {saveState === 'saved' && (
          <p role="status" className="mx-auto max-w-5xl px-6 pb-3 text-[13px] text-surface-600 print:hidden dark:text-slate-400">
            This pack now opens without a connection on this device, including your packing ticks.
          </p>
        )}
      </header>

      <main className="mx-auto max-w-5xl space-y-8 px-6 py-8">
        <div>
          <h1 className="text-3xl font-semibold text-navy-900 dark:text-white">{pack.title}</h1>
          <p className="mt-1.5 text-[15px] text-surface-600 dark:text-slate-400">
            {[pack.start_date && `From ${fmtDate(pack.start_date)}`, `${days.length} days`,
              (plan.costs?.range || plan.costs?.per_person)
                && `${costText(plan.costs.range?.per_person, plan.costs.per_person)} per person`].filter(Boolean).join(', ')}
          </p>
        </div>

        {pack.conditions && <ConditionsPanel result={pack.conditions} />}

        <div className="grid gap-10 lg:grid-cols-[minmax(0,1fr)_19rem] print:block">
          <Section title="Day by day">
            <ol className="space-y-4">
              {days.map((d, i) => {
                const t = d.transfer;
                return (
                  <li key={d.day} className="break-inside-avoid border-l-2 border-navy-200 pl-4 dark:border-navy-700">
                    <p className="text-[13px] text-surface-600 dark:text-slate-400">
                      Day {d.day}{pack.start_date ? `, ${fmtDate(addDays(pack.start_date, i))}` : ''}
                    </p>
                    <p className="text-[16px] font-semibold text-navy-900 dark:text-white">{d.title}</p>
                    {trekLine(d) && <p className="text-[14px] font-medium text-navy-900 dark:text-slate-200">{trekLine(d)}</p>}
                    {t && (
                      <div className="mt-1 text-[14px] text-surface-700 dark:text-slate-300">
                        <p className="flex flex-wrap items-center gap-2">
                          {t.mode.includes('flight') ? <FaPlane aria-hidden /> : <FaBus aria-hidden />}
                          <span><span className="inline-block first-letter:uppercase">{t.mode}</span>, about {hours(t.hours)}</span>
                          <LegBadge leg={legs[d.day]} />
                        </p>
                        {t.alt_mode && t.alt_hours ? <p className="text-[13px] text-surface-600 dark:text-slate-400">Or by {t.alt_mode}: about {hours(t.alt_hours)}</p> : null}
                        <LegAlerts leg={legs[d.day]} />
                      </div>
                    )}
                    {d.activities?.length > 0 && (
                      <p className="mt-1 text-[14px] text-surface-700 dark:text-slate-300">{d.activities.join('. ')}.</p>
                    )}
                    {d.stay && <p className="text-[13px] text-surface-600 dark:text-slate-400">Stay: {d.stay.name}</p>}
                  </li>
                );
              })}
            </ol>
          </Section>

          <div className="space-y-8 print:mt-8">
            <Section title="Emergency numbers">
              <ul className="space-y-2 text-[14px]">
                {pack.emergency.map((e) => (
                  <li key={e.number}>
                    <a href={`tel:${e.number.replace(/[^+\d]/g, '')}`} className="flex items-center gap-2 font-semibold text-navy-900 hover:underline dark:text-white">
                      <FaPhoneAlt aria-hidden className="shrink-0 text-[12px] text-crimson-600" /> <span className="whitespace-nowrap">{e.number}</span>
                      <span className="font-normal text-surface-700 dark:text-slate-300">{e.name}</span>
                    </a>
                    {e.note && <p className="pl-5 text-[12px] text-surface-600 dark:text-slate-400">{e.note}</p>}
                  </li>
                ))}
              </ul>
            </Section>

            <Section title="Permits">
              {pack.permits.length ? (
                <ul className="space-y-2 text-[14px]">
                  {pack.permits.map((p) => (
                    <li key={p.code}>
                      <p className="flex justify-between gap-3 font-medium"><span>{p.name}</span><span className="tabular-nums">{formatNpr(p.fee_npr)}</span></p>
                      <p className="text-[12px] text-surface-600 dark:text-slate-400">{p.note}</p>
                    </li>
                  ))}
                </ul>
              ) : <p className="text-[14px] text-surface-600 dark:text-slate-400">No trekking or park permits on this route.</p>}
            </Section>

            <Section title="Local help" className="print:hidden">
              <p className="text-[14px] text-surface-700 dark:text-slate-300">Need a guide or porter on this route?</p>
              <Link to={`/local-help?${new URLSearchParams({ trip: token, ...(helpDistrict ? { district: helpDistrict } : {}) })}`}
                className="mt-2 inline-block text-[14px] font-semibold text-navy-600 underline-offset-2 hover:underline dark:text-navy-300">
                Find verified guides and porters
              </Link>
            </Section>

            <Section title="Cash">
              <p className="text-[14px] leading-relaxed text-surface-700 dark:text-slate-300">{pack.cash_note}</p>
            </Section>

            <Section title={`Packing list (${packed.filter((p) => pack.packing.includes(p)).length} of ${pack.packing.length} packed)`}>
              <ul className="space-y-1.5 text-[14px]">
                {pack.packing.map((item) => (
                  <li key={item}>
                    <label className="flex cursor-pointer items-start gap-2.5">
                      <input type="checkbox" checked={packed.includes(item)} onChange={() => toggle(item)}
                        className="mt-1 h-4 w-4 shrink-0 accent-navy-600" />
                      <span className={packed.includes(item) ? 'text-surface-500 line-through' : ''}>{item}</span>
                    </label>
                  </li>
                ))}
              </ul>
            </Section>
          </div>
        </div>

        <p className="border-t border-surface-200 pt-4 text-[12px] text-surface-600 dark:border-navy-700 dark:text-slate-400">
          Made with SubhaYatra. Road, weather and flight notes come from news reports, BIPAD and Open-Meteo and can be out
          of date: confirm locally before you travel.
        </p>
      </main>
    </div>
  );
}
