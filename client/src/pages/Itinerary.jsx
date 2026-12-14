import React, { useEffect, useRef, useState } from 'react';
import { useLocation } from 'react-router-dom';
import { useUser } from '@clerk/clerk-react';
import { useToast } from '../contexts/ToastContext';
import { Header } from '../components/header/Header';
import Seo from '../components/Seo';
import Footer from '../components/footer/Footer';
import itineraryService from '../services/itineraryService';
import { API_URL } from '../config/api';
import {
  buildItineraryPayload, durationFromBucket, monthFromDate, planToText, MONTHS,
} from './itinerary/itineraryEngine';
import PlannerForm from './itinerary/PlannerForm';
import PlanView from './itinerary/PlanView';
import SavedTrips from './itinerary/SavedTrips';

const TIPS = [
  ['Best time to go', 'October to November and March to May have clear skies. June to August is monsoon: lowland travel works, mountain flights and trails suffer.'],
  ['Altitude', 'Above 3,000 m, sleep no more than 500 m higher each night and plan a rest day every 1,000 m. Descend if headaches or nausea get worse.'],
  ['Getting around', 'Tourist buses leave Kathmandu and Pokhara around 7:00. Domestic flights save hours but get delayed by weather, so keep a spare day.'],
  ['Money', 'Carry cash in NPR. ATMs work in cities and big trekking hubs, but rarely on trails. Cards are accepted mostly in tourist areas.'],
  ['Permits', 'National parks and conservation areas charge entry fees. Get ACAP and TIMS at the Nepal Tourism Board in Kathmandu or Pokhara.'],
  ['Staying connected', 'Buy an Ncell or NTC SIM with your passport. Data works in most valleys; mountain lodges sell Wi-Fi by the hour.'],
  ['Food and water', 'Dal bhat refills are free and safe at busy lodges. Use a filter or purification tablets rather than buying bottled water.'],
  ['Respect', 'Walk clockwise around stupas, remove shoes at temples and ask before photographing people or ceremonies.'],
];

const TABS = [
  { id: 'create', label: 'Plan a trip' },
  { id: 'generated', label: 'Your plan' },
  { id: 'saved', label: 'Saved trips' },
  { id: 'tips', label: 'Travel tips' },
];

const Itinerary = () => {
  const { showSuccess, showWarning, showInfo } = useToast();
  const { user } = useUser();
  const location = useLocation();
  const clerkId = user?.id || null;
  const userName = user?.fullName || user?.primaryEmailAddress?.emailAddress || null;

  const prefs = location.state?.userPreferences;
  const preselected = location.state?.preselectedDestination;
  const openTab = location.state?.openTab;

  const [activeTab, setActiveTab] = useState(openTab || 'create');
  const [form, setForm] = useState(() => ({
    startDate: '',
    month: prefs?.travelMonth ? MONTHS.indexOf(prefs.travelMonth) + 1 || null : null,
    days: prefs?.tripDuration ? durationFromBucket(prefs.tripDuration) : 7,
    start: 'kathmandu',
    pace: 'balanced',
    tier: 'mid',
    group: 'foreign',
    travellers: Math.max(1, Number(prefs?.travellers) || 1),
    placeIds: [],
    interests: [],
    treks: [],
    guide: false,
    porter: false,
  }));
  const [places, setPlaces] = useState([]);
  const [loadingPlaces, setLoadingPlaces] = useState(true);
  const [plan, setPlan] = useState(null);
  const [isPlanning, setIsPlanning] = useState(false);
  const [planError, setPlanError] = useState(null);
  const [isSaving, setIsSaving] = useState(false);

  const [saved, setSaved] = useState([]);
  const [loadingSaved, setLoadingSaved] = useState(false);
  const [savedError, setSavedError] = useState(null);
  const [deletingId, setDeletingId] = useState(null);
  const preselectDone = useRef(false);

  // All places for the picker.
  useEffect(() => {
    let alive = true;
    fetch(`${API_URL}/api/places?limit=all`)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(`HTTP ${r.status}`))))
      .then((data) => {
        if (!alive) return;
        // Well-known places first: those with a photo and a rating, then A-Z.
        const score = (p) => (p.web_image ? 2 : 0) + (Number(p.rating) || 0) / 5;
        const list = (data.places || []).slice()
          .sort((a, b) => score(b) - score(a) || a.name.localeCompare(b.name));
        setPlaces(list);
      })
      .catch(() => alive && showWarning('Places did not load', 'Check that the backend is running, then reload the page.'))
      .finally(() => alive && setLoadingPlaces(false));
    return () => { alive = false; };
  }, [showWarning]);

  // A place handed over from a detail page.
  useEffect(() => {
    if (!preselected || !places.length || preselectDone.current) return;
    preselectDone.current = true;
    const name = (preselected.name || '').toLowerCase().trim();
    const match = places.find((p) => p.id === preselected.id)
      || places.find((p) => p.name.toLowerCase().trim() === name)
      || places.find((p) => p.name.toLowerCase().includes(name) || name.includes(p.name.toLowerCase()));
    if (match) {
      setForm((f) => ({ ...f, placeIds: f.placeIds.includes(match.id) ? f.placeIds : [...f.placeIds, match.id] }));
      showSuccess('Place added', `${match.name} is in your trip. Add more places or plan now.`);
    }
  }, [preselected, places, showSuccess]);

  const requestFor = (f) => ({
    place_ids: f.placeIds,
    interests: f.interests,
    days: f.days,
    month: monthFromDate(f.startDate) || f.month || null,
    start: f.start,
    pace: f.pace,
    tier: f.tier,
    group: f.group,
    travellers: f.travellers,
    treks: f.treks || [],
    // Only an explicit yes is sent: foreigners get a guide where the law needs one anyway.
    guide: f.guide ? true : undefined,
    porter: Boolean(f.porter),
  });

  const runPlan = async (f = form) => {
    setIsPlanning(true);
    setPlanError(null);
    try {
      const result = await itineraryService.planTrip(requestFor(f));
      setPlan(result);
      setForm(f); // the form only changes once the plan for it exists
      setActiveTab('generated');
      window.scrollTo({ top: 0, behavior: 'smooth' });
    } catch (e) {
      setPlanError(e.message || 'The planner did not respond. Check that the backend is running and try again.');
    } finally {
      setIsPlanning(false);
    }
  };

  const removeStop = (stop) => {
    const base = form.placeIds.length ? form.placeIds : plan.route.filter((r) => !r.trek && r.id != null).map((r) => r.id);
    const drop = new Set(stop.trek ? (stop.place_ids || []) : [stop.id]);
    const next = {
      ...form,
      placeIds: base.filter((x) => !drop.has(x)),
      treks: (form.treks || []).filter((t) => t !== stop.trek),
    };
    runPlan(next);
  };

  // Saved trips.
  const loadSaved = async () => {
    if (!clerkId) { setSaved([]); return; }
    setLoadingSaved(true);
    setSavedError(null);
    try {
      const data = await itineraryService.list(clerkId);
      setSaved(Array.isArray(data) ? data : []);
    } catch {
      setSavedError('Your saved trips did not load. Try again in a moment.');
    } finally {
      setLoadingSaved(false);
    }
  };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { loadSaved(); }, [clerkId]);

  const savePlan = async () => {
    if (!clerkId) { showWarning('Sign in to save', 'Sign in to keep this trip in your account.'); return; }
    setIsSaving(true);
    try {
      await itineraryService.create(clerkId, userName, buildItineraryPayload(plan, form.startDate));
      showSuccess('Trip saved', 'Find it any time under Saved trips.');
      loadSaved();
    } catch {
      showWarning('Trip not saved', 'The server did not accept the trip. Try again in a moment.');
    } finally {
      setIsSaving(false);
    }
  };

  const deleteTrip = async (id) => {
    if (!window.confirm('Delete this saved trip? This cannot be undone.')) return;
    setDeletingId(id);
    try {
      await itineraryService.remove(id, clerkId);
      showSuccess('Trip deleted', 'It has been removed from your account.');
      loadSaved();
    } catch {
      showWarning('Trip not deleted', 'Try again in a moment.');
    } finally {
      setDeletingId(null);
    }
  };

  const copyPlan = async () => {
    try {
      await navigator.clipboard.writeText(planToText(plan));
      showSuccess('Copied', 'The plan is on your clipboard as text.');
    } catch {
      showInfo('Copy not available', 'Your browser blocked clipboard access. Use Print instead.');
    }
  };

  return (
    <div className="min-h-screen bg-surface-50 text-gray-900 dark:bg-navy-900 dark:text-white">
      <Seo
        title="Nepal itinerary planner"
        description="Plan a Nepal trip that follows real roads and flights: route order, travel time, season and altitude checks, permits and costs in NPR."
      />
      <Header />

      <section className="mx-auto max-w-6xl px-6 pb-6 pt-28 sm:pt-32 print:hidden">
        <h1 className="text-4xl font-semibold text-navy-900 dark:text-white sm:text-5xl">Plan a trip, day by day</h1>
        <p className="mt-3 max-w-2xl text-[17px] leading-relaxed text-surface-600 dark:text-slate-400">
          Choose places and dates. The planner puts them in a sensible route, counts real bus and flight times,
          adds rest days at altitude and lists the permits and costs in rupees.
        </p>
        <div role="tablist" aria-label="Itinerary views"
          className="mt-8 inline-flex max-w-full gap-1 overflow-x-auto rounded-full bg-surface-200/70 p-1 dark:bg-navy-800">
          {TABS.filter((t) => t.id !== 'generated' || plan).map((t) => (
            <button key={t.id} role="tab" type="button" aria-selected={activeTab === t.id} onClick={() => setActiveTab(t.id)}
              className={`whitespace-nowrap rounded-full px-4 py-2 text-[14px] font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-navy-500 ${
                activeTab === t.id
                  ? 'bg-white text-navy-900 shadow-sm dark:bg-navy-600 dark:text-white'
                  : 'text-surface-600 hover:text-navy-900 dark:text-slate-400 dark:hover:text-white'}`}>
              {t.label}
            </button>
          ))}
        </div>
      </section>

      <main className="mx-auto max-w-6xl px-6 pb-24 pt-6">
        {activeTab === 'create' && (
          <>
            {planError && (
              <p role="alert" className="mb-6 rounded-lg border border-crimson-400 bg-crimson-50 px-4 py-3 text-crimson-700 dark:bg-crimson-700/20 dark:text-crimson-100">
                {planError}
              </p>
            )}
            <PlannerForm form={form} setForm={setForm} places={places} loadingPlaces={loadingPlaces}
              onSubmit={() => runPlan()} isPlanning={isPlanning} />
          </>
        )}

        {activeTab === 'generated' && planError && (
          <p role="alert" className="mb-6 rounded-lg border border-crimson-400 bg-crimson-50 px-4 py-3 text-crimson-700 dark:bg-crimson-700/20 dark:text-crimson-100">
            The plan was not updated: {planError}
          </p>
        )}
        {activeTab === 'generated' && plan && (
          <PlanView plan={plan} startDate={form.startDate} onRemoveStop={removeStop}
            onEdit={() => setActiveTab('create')} onSave={savePlan} onCopy={copyPlan}
            isSaving={isSaving} isPlanning={isPlanning} />
        )}

        {activeTab === 'saved' && (
          <SavedTrips signedIn={Boolean(clerkId)} trips={saved} loading={loadingSaved} error={savedError}
            onRetry={loadSaved} onDelete={deleteTrip} deletingId={deletingId} />
        )}

        {activeTab === 'tips' && (
          <dl className="grid max-w-4xl gap-x-10 gap-y-7 sm:grid-cols-2">
            {TIPS.map(([title, text]) => (
              <div key={title}>
                <dt className="text-[17px] font-semibold text-navy-900 dark:text-white">{title}</dt>
                <dd className="mt-1.5 text-[15px] leading-relaxed text-surface-600 dark:text-slate-400">{text}</dd>
              </div>
            ))}
          </dl>
        )}
      </main>

      <div className="print:hidden"><Footer /></div>
    </div>
  );
};

export default Itinerary;
