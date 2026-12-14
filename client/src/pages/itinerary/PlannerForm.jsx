import React, { useEffect, useMemo, useState } from 'react';
import { FaSearch, FaTimes, FaSpinner } from 'react-icons/fa';
import { MONTHS, INTERESTS, START_CITIES, monthFromDate } from './itineraryEngine';
import itineraryService from '../../services/itineraryService';

const field = 'mt-1.5 w-full rounded-lg border border-surface-300 bg-white px-3 py-2.5 text-[15px] text-navy-900 focus:border-navy-500 focus:outline-none focus:ring-2 focus:ring-navy-500/30 dark:border-navy-700 dark:bg-navy-800 dark:text-white';
const label = 'block text-[14px] font-medium text-navy-900 dark:text-slate-200';
const hint = 'mt-1 text-[13px] text-surface-600 dark:text-slate-400';

const Segmented = ({ name, value, options, onChange }) => (
  <div role="radiogroup" aria-label={name} className="mt-1.5 grid auto-cols-fr grid-flow-col gap-1 rounded-lg bg-surface-200/70 p-1 dark:bg-navy-800">
    {options.map((o) => (
      <button
        key={o.value}
        type="button"
        role="radio"
        aria-checked={value === o.value}
        onClick={() => onChange(o.value)}
        className={`rounded-md px-2 py-2 text-[14px] font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-navy-500 ${
          value === o.value
            ? 'bg-white text-navy-900 shadow-sm dark:bg-navy-600 dark:text-white'
            : 'text-surface-600 hover:text-navy-900 dark:text-slate-400 dark:hover:text-white'
        }`}
      >
        {o.label}
      </button>
    ))}
  </div>
);

const PAGE = 8;

export default function PlannerForm({ form, setForm, places, loadingPlaces, onSubmit, isPlanning }) {
  const [query, setQuery] = useState('');
  const [shown, setShown] = useState(PAGE);
  const [treks, setTreks] = useState([]);
  const set = (k, v) => setForm((f) => ({ ...f, [k]: v }));
  const chosenTreks = form.treks || [];

  useEffect(() => {
    let alive = true;
    itineraryService.listTreks()
      .then((list) => alive && setTreks(Array.isArray(list) ? list : []))
      .catch(() => alive && setTreks([]));
    return () => { alive = false; };
  }, []);
  const dateMonth = monthFromDate(form.startDate);

  const byId = useMemo(() => new Map(places.map((p) => [p.id, p])), [places]);
  const matches = useMemo(() => {
    const q = query.trim().toLowerCase();
    const list = q
      ? places.filter((p) => `${p.name} ${p.location || ''} ${p.province || ''}`.toLowerCase().includes(q))
      : places;
    return list.filter((p) => !form.placeIds.includes(p.id));
  }, [places, query, form.placeIds]);

  const togglePlace = (id) => set('placeIds', form.placeIds.includes(id)
    ? form.placeIds.filter((x) => x !== id) : [...form.placeIds, id]);
  const toggleInterest = (v) => set('interests', form.interests.includes(v)
    ? form.interests.filter((x) => x !== v) : [...form.interests, v]);

  const toggleTrek = (id) => set('treks', chosenTreks.includes(id)
    ? chosenTreks.filter((x) => x !== id) : [...chosenTreks, id]);

  const canPlan = form.placeIds.length > 0 || form.interests.length > 0 || chosenTreks.length > 0;

  return (
    <form
      onSubmit={(e) => { e.preventDefault(); if (canPlan) onSubmit(); }}
      className="grid gap-10 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]"
    >
      {/* Trip basics */}
      <fieldset className="space-y-6">
        <legend className="text-xl font-semibold text-navy-900 dark:text-white">Your trip</legend>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label htmlFor="startDate" className={label}>Start date</label>
            <input id="startDate" type="date" className={field} value={form.startDate}
              onChange={(e) => set('startDate', e.target.value)} />
          </div>
          <div>
            <label htmlFor="month" className={label}>Or month</label>
            <select id="month" className={field} disabled={Boolean(dateMonth)}
              value={dateMonth || form.month || ''}
              onChange={(e) => set('month', e.target.value ? Number(e.target.value) : null)}>
              <option value="">Not sure yet</option>
              {MONTHS.map((m, i) => <option key={m} value={i + 1}>{m}</option>)}
            </select>
          </div>
        </div>
        <p className={hint}>The month decides season warnings: monsoon, winter passes and the best time for each place.</p>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label htmlFor="days" className={label}>Days</label>
            <input id="days" type="number" min={1} max={45} className={field} value={form.days}
              onChange={(e) => set('days', Math.max(1, Math.min(45, Number(e.target.value) || 1)))} />
          </div>
          <div>
            <label htmlFor="start" className={label}>Starting from</label>
            <select id="start" className={field} value={form.start} onChange={(e) => set('start', e.target.value)}>
              {START_CITIES.map((c) => <option key={c.value} value={c.value}>{c.label}</option>)}
            </select>
          </div>
        </div>

        <div>
          <span className={label}>Pace</span>
          <Segmented name="Pace" value={form.pace} onChange={(v) => set('pace', v)} options={[
            { value: 'relaxed', label: 'Relaxed' }, { value: 'balanced', label: 'Balanced' }, { value: 'packed', label: 'Packed' }]} />
        </div>

        <div>
          <span className={label}>Budget</span>
          <Segmented name="Budget" value={form.tier} onChange={(v) => set('tier', v)} options={[
            { value: 'budget', label: 'Budget' }, { value: 'mid', label: 'Mid-range' }, { value: 'luxury', label: 'Comfort' }]} />
          <p className={hint}>Comfort takes domestic flights where they exist; budget takes buses.</p>
        </div>

        <div className="grid grid-cols-[6rem_1fr] gap-4">
          <div>
            <label htmlFor="travellers" className={label}>People</label>
            <input id="travellers" type="number" min={1} max={20} className={field} value={form.travellers}
              onChange={(e) => set('travellers', Math.max(1, Math.min(20, Number(e.target.value) || 1)))} />
          </div>
          <div>
            <span className={label}>Travellers are</span>
            <Segmented name="Nationality" value={form.group} onChange={(v) => set('group', v)} options={[
              { value: 'nepali', label: 'Nepali' }, { value: 'saarc', label: 'SAARC' }, { value: 'foreign', label: 'Foreign' }]} />
          </div>
        </div>
        <p className={hint}>Park and permit fees differ for Nepali, SAARC and other foreign nationals.</p>

        <div className="space-y-2">
          <label className="flex items-start gap-3 text-[15px] text-navy-900 dark:text-slate-200">
            <input type="checkbox" className="mt-1 h-4 w-4 accent-navy-600" checked={Boolean(form.guide)}
              onChange={(e) => set('guide', e.target.checked)} />
            <span>
              Licensed guide on treks
              <span className={`block ${hint} mt-0.5`}>
                {form.group === 'nepali'
                  ? 'Optional for Nepali citizens.'
                  : 'Required for foreign and SAARC trekkers in most areas, and added there anyway. Tick to add one in the Everest region too.'}
              </span>
            </span>
          </label>
          <label className="flex items-start gap-3 text-[15px] text-navy-900 dark:text-slate-200">
            <input type="checkbox" className="mt-1 h-4 w-4 accent-navy-600" checked={Boolean(form.porter)}
              onChange={(e) => set('porter', e.target.checked)} />
            <span>
              Porter on treks
              <span className={`block ${hint} mt-0.5`}>One porter for every two people carries up to about 20 kg.</span>
            </span>
          </label>
        </div>
      </fieldset>

      {/* Places */}
      <fieldset className="min-w-0 space-y-5">
        <legend className="text-xl font-semibold text-navy-900 dark:text-white">Where to</legend>
        <p className="text-[15px] text-surface-600 dark:text-slate-400">
          Pick places in any order. The planner arranges them into a route that does not double back.
        </p>

        {form.placeIds.length > 0 && (
          <ul className="flex flex-wrap gap-2" aria-label="Chosen places">
            {form.placeIds.map((id) => (
              <li key={id}>
                <button type="button" onClick={() => togglePlace(id)}
                  className="inline-flex items-center gap-2 rounded-full bg-navy-600 py-1.5 pl-3.5 pr-2.5 text-[14px] font-medium text-white hover:bg-navy-500 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-400"
                  aria-label={`Remove ${byId.get(id)?.name || id}`}>
                  <span className="capitalize">{byId.get(id)?.name || `Place ${id}`}</span>
                  <FaTimes className="text-[11px] opacity-80" />
                </button>
              </li>
            ))}
          </ul>
        )}

        {treks.length > 0 && (
          <div>
            <span className={label}>Classic treks</span>
            <p className={hint}>Planned stage by stage with sleeping altitudes and rest days. Choose up to 3.</p>
            <ul className="mt-2 grid gap-2 sm:grid-cols-2" aria-label="Classic treks">
              {treks.map((tk) => {
                const on = chosenTreks.includes(tk.id);
                return (
                  <li key={tk.id}>
                    <button type="button" aria-pressed={on} onClick={() => toggleTrek(tk.id)}
                      disabled={!on && chosenTreks.length >= 3}
                      className={`flex w-full flex-col rounded-lg border px-3.5 py-2.5 text-left transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-navy-500 disabled:opacity-40 ${
                        on ? 'border-amber-500 bg-amber-50 dark:bg-amber-500/15'
                          : 'border-surface-300 hover:border-navy-400 dark:border-navy-700'}`}>
                      <span className="font-medium text-navy-900 dark:text-white">{tk.name}</span>
                      <span className="text-[13px] text-surface-600 dark:text-slate-400">
                        {tk.days} walking days, up to {Number(tk.max_alt).toLocaleString('en-US')} m
                      </span>
                    </button>
                  </li>
                );
              })}
            </ul>
          </div>
        )}

        <div className="relative">
          <FaSearch className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-surface-500" aria-hidden />
          <label htmlFor="placeSearch" className="sr-only">Search places</label>
          <input id="placeSearch" type="search" placeholder="Search 1,000+ places: Pokhara, Ilam, Rara…"
            className={`${field} mt-0 pl-9`} value={query}
            onChange={(e) => { setQuery(e.target.value); setShown(PAGE); }} />
        </div>

        {loadingPlaces ? (
          <p className="flex items-center gap-2 text-surface-600 dark:text-slate-400"><FaSpinner className="animate-spin" /> Loading places…</p>
        ) : (
          <>
            <ul className="divide-y divide-surface-200 overflow-hidden rounded-xl border border-surface-200 dark:divide-navy-700 dark:border-navy-700">
              {matches.slice(0, shown).map((p) => (
                <li key={p.id}>
                  <button type="button" onClick={() => togglePlace(p.id)}
                    className="flex w-full items-center justify-between gap-4 bg-white px-4 py-3 text-left hover:bg-navy-50 focus-visible:bg-navy-50 focus-visible:outline-none dark:bg-navy-900 dark:hover:bg-navy-800">
                    <span className="min-w-0">
                      <span className="block truncate font-medium capitalize text-navy-900 dark:text-white">{p.name}</span>
                      <span className="block truncate text-[13px] text-surface-600 dark:text-slate-400">
                        {[p.location, p.type].filter(Boolean).join(', ')}
                      </span>
                    </span>
                    <span className="shrink-0 text-[14px] font-medium text-navy-600 dark:text-navy-300">Add</span>
                  </button>
                </li>
              ))}
              {matches.length === 0 && (
                <li className="px-4 py-6 text-center text-surface-600 dark:text-slate-400">
                  No place matches “{query}”. Try a district name instead.
                </li>
              )}
            </ul>
            {matches.length > shown && (
              <button type="button" onClick={() => setShown((s) => s + PAGE)}
                className="text-[14px] font-medium text-navy-600 hover:underline dark:text-navy-300">
                Show more ({matches.length - shown} left)
              </button>
            )}
          </>
        )}

        <div className="pt-2">
          <span className={label}>No places in mind? Choose what you enjoy</span>
          <div className="mt-2 flex flex-wrap gap-2">
            {INTERESTS.map((i) => {
              const on = form.interests.includes(i.value);
              return (
                <button key={i.value} type="button" aria-pressed={on} onClick={() => toggleInterest(i.value)}
                  className={`rounded-full border px-3.5 py-1.5 text-[14px] transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-navy-500 ${
                    on ? 'border-amber-500 bg-amber-100 text-amber-700 dark:bg-amber-500/20 dark:text-amber-300'
                      : 'border-surface-300 text-surface-700 hover:border-navy-400 dark:border-navy-700 dark:text-slate-300'}`}>
                  {i.label}
                </button>
              );
            })}
          </div>
          <p className={hint}>Used only when no places are chosen: the planner picks in-season places near your start.</p>
        </div>

        <button type="submit" disabled={!canPlan || isPlanning}
          className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-crimson-600 px-6 py-3.5 text-[16px] font-semibold text-white transition-colors hover:bg-crimson-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-crimson-400 focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50 sm:w-auto">
          {isPlanning && <FaSpinner className="animate-spin" />}
          {isPlanning ? 'Planning your route…' : 'Plan my trip'}
        </button>
        {!canPlan && <p className={hint}>Choose at least one place, trek or interest.</p>}
      </fieldset>
    </form>
  );
}
