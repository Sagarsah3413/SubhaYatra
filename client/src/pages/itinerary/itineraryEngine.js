/**
 * Itinerary helpers — pure, UI-free logic for the Itinerary page.
 *
 * Planning itself happens on the backend (POST /api/itineraries/plan), which
 * orders the route, sizes stays, adds transfer/acclimatisation/buffer days and
 * prices everything in NPR. This module only maps a plan into the save payload
 * and formats values for display.
 */

import { formatCost, formatNprRange } from '../../utils/money';

export const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July',
  'August', 'September', 'October', 'November', 'December'];

export const INTERESTS = [
  { value: 'Cultural & Religious Sites', label: 'Temples and heritage' },
  { value: 'Natural Attractions', label: 'Lakes, views and nature' },
  { value: 'Trekking & Adventure', label: 'Trekking and adventure' },
  { value: 'Village & Rural Tourism', label: 'Villages and homestays' },
  { value: 'Wildlife & Conservation', label: 'Wildlife and jungle' },
  { value: 'Urban & Modern Attractions', label: 'City life' },
];

export const START_CITIES = [
  { value: 'kathmandu', label: 'Kathmandu' },
  { value: 'pokhara', label: 'Pokhara' },
  { value: 'chitwan', label: 'Chitwan (Sauraha)' },
  { value: 'lumbini', label: 'Lumbini / Bhairahawa' },
  { value: 'biratnagar', label: 'Biratnagar' },
  { value: 'nepalgunj', label: 'Nepalgunj' },
  { value: 'dhangadhi', label: 'Dhangadhi' },
];

/** "NPR 12,34,567" — Nepali/Indian digit grouping. */
export const formatNpr = (value) => {
  const n = Math.round(Number(value) || 0);
  return `NPR ${n.toLocaleString('en-IN')}`;
};

/** One line for a trek stage day: sleeping altitude and time on foot. */
export const trekLine = (day) => {
  const t = day?.trek;
  if (!t || !t.stage) return null;
  const alt = `Sleep at ${Number(t.alt).toLocaleString('en-US')} m.`;
  if (t.kind === 'acclimatise') return `${alt} Rest day: short hike higher, back down to sleep.`;
  return `${alt} About ${t.hours} h on foot.`;
};

/** Cost text for a plan field: the range when present, else the older single number. */
export const costText = (range, legacyNumber) => {
  const { text, legacy } = formatCost(range ?? legacyNumber);
  return legacy ? `${text}, estimate (older plan)` : text;
};

/** ISO date (YYYY-MM-DD) plus n days, in UTC so time zones never shift it. */
export const addDays = (iso, n) => {
  const d = new Date(`${iso}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
};

/** Month number 1-12 from an ISO date, or null. */
export const monthFromDate = (iso) => {
  if (!iso || !/^\d{4}-\d{2}-\d{2}$/.test(iso)) return null;
  return Number(iso.slice(5, 7));
};

/** Map a recommendations-page duration bucket ("4-7") to a day count. */
export const durationFromBucket = (bucket) => (
  { '1-3': 3, '4-7': 7, '8-14': 10, '15+': 14 }[bucket] || 7
);

/**
 * Map a backend plan into the POST /api/itineraries payload.
 *
 * Each activity of each day becomes one ItineraryItem row with the day's real
 * place id (null for the start hub), the stay as a note, and a running
 * order_index. A day without activities is still recorded by its title.
 * Dates are real only when the traveller picked a start date.
 */
export const buildItineraryPayload = (plan, startDate) => {
  const items = [];
  let orderIndex = 0;
  const days = plan.dailyPlan || [];

  days.forEach((day) => {
    const base = {
      day_number: day.day ?? null,
      place_id: day.place?.id ?? null,
      place_name: day.place?.name || '',
      notes: day.stay?.name || '',
    };
    const acts = Array.isArray(day.activities) && day.activities.length
      ? day.activities : [day.title || ''];
    acts.forEach((activity) => {
      items.push({ ...base, activity: String(activity ?? ''), order_index: orderIndex++ });
    });
  });

  const hasDate = Boolean(monthFromDate(startDate));
  return {
    title: plan.title,
    description: plan.summary,
    total_budget: plan.costs?.range?.total
      ? formatNprRange(plan.costs.range.total) : `NPR ${Math.round(plan.costs?.total || 0)}`,
    is_public: false,
    start_date: hasDate ? startDate : null,
    end_date: hasDate && days.length ? addDays(startDate, days.length - 1) : null,
    items,
    plan_json: plan,
  };
};

/** Plain-text version of a plan for copying or sharing. */
export const planToText = (plan) => {
  const lines = [plan.title, plan.summary, ''];
  (plan.dailyPlan || []).forEach((d) => {
    lines.push(`Day ${d.day}: ${d.title}`);
    const trek = trekLine(d);
    if (trek) lines.push(`  ${trek}`);
    (d.activities || []).forEach((a) => lines.push(`  - ${a}`));
    if (d.stay?.name) lines.push(`  Stay: ${d.stay.name}`);
  });
  if (plan.permits?.length) {
    lines.push('', 'Permits:');
    plan.permits.forEach((p) => lines.push(`  - ${p.name}: ${formatNpr(p.fee_npr)}`));
  }
  const c = plan.costs || {};
  lines.push('', `Estimated cost: ${costText(c.range?.per_person, c.per_person)} per person`
    + ` (${costText(c.range?.total, c.total)} in all)`);
  if (c.checked) lines.push(`Prices checked ${c.checked}; 1 USD = NPR ${c.usd_npr}.`);
  return lines.join('\n');
};
