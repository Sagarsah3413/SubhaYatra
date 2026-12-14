import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useUser } from '@clerk/clerk-react';
import { FaCheckCircle, FaPhoneAlt, FaEnvelope, FaGlobe, FaSpinner } from 'react-icons/fa';
import Header from '../components/header/Header';
import Footer from '../components/footer/Footer';
import Seo from '../components/Seo';
import {
  listProviders, revealContact, applyAsProvider, COMMON_DISTRICTS,
} from '../services/providerService';

const KINDS = [['', 'Everyone'], ['guide', 'Guides'], ['porter', 'Porters'], ['agency', 'Agencies']];
const KIND_NAME = { guide: 'Guide', porter: 'Porter', agency: 'Agency' };
const title = (d) => d.charAt(0).toUpperCase() + d.slice(1);
const input = 'w-full rounded-lg border border-surface-300 bg-white px-3 py-2 text-[15px] focus:outline-none focus:ring-2 focus:ring-navy-500 dark:border-navy-700 dark:bg-navy-900';

function Contact({ provider, tripToken }) {
  const [state, setState] = useState({ status: 'idle' });
  const show = async () => {
    setState({ status: 'loading' });
    try {
      setState({ status: 'shown', contact: await revealContact(provider.id, tripToken) });
    } catch (e) {
      setState({ status: 'error', message: e.status === 429 ? 'Too many requests from your network. Try again in an hour.' : 'Contact details did not load. Try again.' });
    }
  };
  if (state.status === 'shown') {
    const c = state.contact;
    return (
      <ul className="mt-3 space-y-1 text-[15px]">
        <li><a href={`tel:${c.phone.replace(/[^+\d]/g, '')}`} className="inline-flex items-center gap-2 font-semibold text-navy-900 hover:underline dark:text-white"><FaPhoneAlt aria-hidden className="text-[12px]" /> {c.phone}</a></li>
        {c.email && <li><a href={`mailto:${c.email}`} className="inline-flex items-center gap-2 text-navy-700 hover:underline dark:text-navy-200"><FaEnvelope aria-hidden className="text-[12px]" /> {c.email}</a></li>}
        {c.website && <li><a href={c.website} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-2 text-navy-700 hover:underline dark:text-navy-200"><FaGlobe aria-hidden className="text-[12px]" /> {c.website.replace(/^https?:\/\//, '')}</a></li>}
      </ul>
    );
  }
  return (
    <div className="mt-3">
      <button type="button" onClick={show} disabled={state.status === 'loading'}
        className="inline-flex items-center gap-2 rounded-lg border border-navy-300 px-3.5 py-2 text-[14px] font-semibold text-navy-900 hover:bg-navy-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-navy-500 disabled:opacity-60 dark:border-navy-600 dark:text-white dark:hover:bg-navy-700">
        {state.status === 'loading' && <FaSpinner className="animate-spin" aria-hidden />} Show contact details
      </button>
      {state.status === 'error' && <p role="alert" className="mt-2 text-[13px] text-crimson-600">{state.message}</p>}
    </div>
  );
}

function ApplyForm({ clerkId }) {
  const [form, setForm] = useState({ name: '', kind: 'guide', districts: '', languages: '', licence_no: '', phone: '', email: '', price_note: '' });
  const [state, setState] = useState({ status: 'idle' });
  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }));

  if (!clerkId) {
    return <p className="text-[15px] text-surface-600 dark:text-slate-400">Sign in to apply. We list you after checking your details.</p>;
  }
  if (state.status === 'done') {
    return <p role="status" className="text-[15px] text-navy-900 dark:text-white">Application received. We will check your licence and list you once approved.</p>;
  }
  const submit = async (e) => {
    e.preventDefault();
    setState({ status: 'saving' });
    try {
      const districts = form.districts.split(',').map((d) => d.trim().toLowerCase()).filter(Boolean);
      await applyAsProvider(clerkId, { ...form, districts });
      setState({ status: 'done' });
    } catch (err) {
      setState({ status: 'error', message: err.message });
    }
  };
  const field = (k, label, props = {}) => (
    <label className="block text-[14px] font-medium text-navy-900 dark:text-slate-200">
      {label}
      <input className={`${input} mt-1`} value={form[k]} onChange={set(k)} {...props} />
    </label>
  );
  return (
    <form onSubmit={submit} className="grid gap-4 sm:grid-cols-2">
      {field('name', 'Your name or agency name', { required: true, maxLength: 160 })}
      <label className="block text-[14px] font-medium text-navy-900 dark:text-slate-200">
        You are a
        <select className={`${input} mt-1`} value={form.kind} onChange={set('kind')}>
          <option value="guide">Guide</option><option value="porter">Porter</option><option value="agency">Agency</option>
        </select>
      </label>
      {field('districts', 'Districts you work in (comma separated)', { required: true, placeholder: 'kaski, mustang' })}
      {field('languages', 'Languages', { placeholder: 'English, Nepali' })}
      {field('licence_no', 'Licence number (needed for the Verified badge)')}
      {field('phone', 'Phone', { required: true, type: 'tel', placeholder: '+977-98…' })}
      {field('email', 'Email (optional)', { type: 'email' })}
      {field('price_note', 'Typical price (optional)', { placeholder: 'NPR 3,000 per day' })}
      <div className="sm:col-span-2">
        {state.status === 'error' && <p role="alert" className="mb-3 text-[14px] text-crimson-600">{state.message}</p>}
        <button type="submit" disabled={state.status === 'saving'}
          className="rounded-lg bg-crimson-600 px-4 py-2.5 text-[14px] font-semibold text-white hover:bg-crimson-700 disabled:opacity-60">
          {state.status === 'saving' ? 'Sending…' : 'Send application'}
        </button>
      </div>
    </form>
  );
}

export default function LocalHelp() {
  const [params, setParams] = useSearchParams();
  const district = params.get('district') || '';
  const kind = params.get('kind') || '';
  const tripToken = params.get('trip') || '';
  const { user } = useUser();
  const [state, setState] = useState({ status: 'loading', rows: [] });

  useEffect(() => {
    let live = true;
    setState((s) => ({ ...s, status: 'loading' }));
    listProviders({ district, kind })
      .then((rows) => live && setState({ status: 'ready', rows }))
      .catch(() => live && setState({ status: 'error', rows: [] }));
    return () => { live = false; };
  }, [district, kind]);

  const setFilter = (k, v) => {
    const next = new URLSearchParams(params);
    if (v) next.set(k, v); else next.delete(k);
    setParams(next, { replace: true });
  };

  return (
    <div className="min-h-screen bg-surface-50 text-gray-900 dark:bg-navy-900 dark:text-white">
      <Seo title="Local guides, porters and agencies in Nepal" description="Find guides, porters and agencies by district. Verified listings have a licence checked by our team." />
      <Header />
      <main className="mx-auto max-w-5xl px-6 pb-24 pt-28 sm:pt-32">
        <h1 className="text-4xl font-semibold text-navy-900 dark:text-white">Local help</h1>
        <p className="mt-3 max-w-2xl text-[17px] leading-relaxed text-surface-600 dark:text-slate-400">
          Guides, porters and agencies, by district. <strong className="font-semibold text-navy-900 dark:text-white">Verified</strong> means
          our team checked their government licence. Agree the price, the route and what is included before you set off.
        </p>

        <div className="mt-8 flex flex-wrap items-end gap-4">
          <div role="radiogroup" aria-label="Kind of help" className="inline-flex gap-1 rounded-full bg-surface-200/70 p-1 dark:bg-navy-800">
            {KINDS.map(([v, label]) => (
              <button key={label} type="button" role="radio" aria-checked={kind === v} onClick={() => setFilter('kind', v)}
                className={`rounded-full px-4 py-2 text-[14px] font-medium ${kind === v ? 'bg-white text-navy-900 shadow-sm dark:bg-navy-600 dark:text-white' : 'text-surface-600 dark:text-slate-400'}`}>
                {label}
              </button>
            ))}
          </div>
          <label className="text-[14px] font-medium text-navy-900 dark:text-slate-200">
            District
            <select className={`${input} mt-1 min-w-[12rem]`} value={district} onChange={(e) => setFilter('district', e.target.value)}>
              <option value="">All districts</option>
              {[...new Set([district, ...COMMON_DISTRICTS].filter(Boolean))].map((d) => <option key={d} value={d}>{title(d)}</option>)}
            </select>
          </label>
        </div>

        <section aria-live="polite" className="mt-8">
          {state.status === 'loading' && <p className="flex items-center gap-2 text-surface-600"><FaSpinner className="animate-spin" aria-hidden /> Loading…</p>}
          {state.status === 'error' && <p role="alert" className="text-crimson-600">The directory did not load. Try again in a moment.</p>}
          {state.status === 'ready' && !state.rows.length && (
            <p className="rounded-xl border border-surface-200 bg-white p-6 text-surface-600 dark:border-navy-700 dark:bg-navy-800 dark:text-slate-400">
              Nobody is listed {district ? `in ${title(district)} ` : ''}yet. Try all districts, or ask at the Tourist Police (1144) or the Nepal Tourism Board office.
            </p>
          )}
          <ul className="grid gap-4 md:grid-cols-2">
            {state.rows.map((p) => (
              <li key={p.id} className="rounded-xl border border-surface-200 bg-white p-5 dark:border-navy-700 dark:bg-navy-800">
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <h2 className="text-[17px] font-semibold text-navy-900 dark:text-white">{p.name}</h2>
                  {p.verified ? (
                    <span className="inline-flex items-center gap-1.5 rounded-full bg-green-600 px-2.5 py-0.5 text-[12px] font-semibold text-white"><FaCheckCircle aria-hidden /> Verified</span>
                  ) : p.is_sample ? (
                    <span className="rounded-full bg-surface-200 px-2.5 py-0.5 text-[12px] font-semibold text-surface-700 dark:bg-navy-700 dark:text-slate-300">Sample listing</span>
                  ) : (
                    <span className="rounded-full bg-surface-100 px-2.5 py-0.5 text-[12px] text-surface-600 dark:bg-navy-700 dark:text-slate-400">Not verified yet</span>
                  )}
                </div>
                <p className="mt-1 text-[14px] text-surface-600 dark:text-slate-400">
                  {[KIND_NAME[p.kind], p.districts.map(title).join(', '), p.languages].filter(Boolean).join('. ')}
                </p>
                {p.price_note && <p className="mt-1 text-[14px] text-surface-700 dark:text-slate-300">{p.price_note}</p>}
                {p.about && <p className="mt-2 text-[14px] text-surface-700 dark:text-slate-300">{p.about}</p>}
                <Contact provider={p} tripToken={tripToken} />
              </li>
            ))}
          </ul>
        </section>

        <section className="mt-16 max-w-3xl">
          <h2 className="text-2xl font-semibold text-navy-900 dark:text-white">Work as a guide, porter or agency?</h2>
          <p className="mt-2 mb-5 text-[15px] text-surface-600 dark:text-slate-400">
            Listing is free. Travellers see your details only when they ask for them.
          </p>
          <ApplyForm clerkId={user?.id || null} />
        </section>
      </main>
      <Footer />
    </div>
  );
}
