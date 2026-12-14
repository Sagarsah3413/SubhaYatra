import { describe, it, expect } from 'vitest';
import { buildItineraryPayload, formatNpr, addDays, monthFromDate, planToText, trekLine } from '../pages/itinerary/itineraryEngine';

const plan = {
  title: '4 days in Nepal: Kathmandu → Pokhara',
  summary: '1 stop from Kathmandu, balanced pace, mid budget.',
  inputs: { tier: 'mid' },
  costs: { total: 50000, currency: 'NPR' },
  dailyPlan: [
    { day: 1, kind: 'transfer', title: 'Travel to Pokhara', place: { id: 783, name: 'Pokhara' },
      activities: ['Tourist bus from Kathmandu (~7 h)', 'Check in'], stay: { name: "Hotel Young's Stupa" } },
    { day: 2, kind: 'explore', title: 'Explore Pokhara', place: { id: 783, name: 'Pokhara' },
      activities: ['Boating'], stay: null },
    { day: 3, kind: 'return', title: 'Return to Kathmandu', place: { id: null, name: 'Kathmandu' },
      activities: [], stay: null },
  ],
};

describe('buildItineraryPayload', () => {
  it('maps each activity to an item with real place ids', () => {
    const p = buildItineraryPayload(plan, '2026-10-05');
    expect(p.items).toHaveLength(4); // 2 + 1 + 1 (empty day still recorded)
    expect(p.items[0]).toMatchObject({ day_number: 1, place_id: 783, place_name: 'Pokhara',
      activity: 'Tourist bus from Kathmandu (~7 h)', notes: "Hotel Young's Stupa", order_index: 0 });
    expect(p.items[3]).toMatchObject({ day_number: 3, place_id: null, activity: 'Return to Kathmandu' });
    expect(p.items.map((i) => i.order_index)).toEqual([0, 1, 2, 3]);
  });

  it('stores real dates when a start date is given', () => {
    const p = buildItineraryPayload(plan, '2026-10-05');
    expect(p.start_date).toBe('2026-10-05');
    expect(p.end_date).toBe('2026-10-07');
    expect(p.total_budget).toBe('NPR 50000');
  });

  it('carries the full plan for the trip pack', () => {
    const p = buildItineraryPayload(plan, '2026-10-05');
    expect(p.plan_json).toBe(plan);
  });

  it('sends null dates without a start date', () => {
    const p = buildItineraryPayload(plan, '');
    expect(p.start_date).toBeNull();
    expect(p.end_date).toBeNull();
  });
});

describe('helpers', () => {
  it('formats NPR with Nepali digit grouping', () => {
    expect(formatNpr(1234567)).toBe('NPR 12,34,567');
    expect(formatNpr(0)).toBe('NPR 0');
  });

  it('adds days across month ends', () => {
    expect(addDays('2026-10-30', 3)).toBe('2026-11-02');
  });

  it('reads the month from an ISO date', () => {
    expect(monthFromDate('2026-07-14')).toBe(7);
    expect(monthFromDate('')).toBeNull();
  });
});

describe('trek and cost text', () => {
  it('describes a trek stage day', () => {
    expect(trekLine({ trek: { stage: 2, alt: 3440, hours: 6, kind: 'walk' } }))
      .toBe('Sleep at 3,440 m. About 6 h on foot.');
    expect(trekLine({ trek: { stage: 3, alt: 3440, hours: 3, kind: 'acclimatise' } }))
      .toBe('Sleep at 3,440 m. Rest day: short hike higher, back down to sleep.');
    expect(trekLine({ trek: { stage: null, alt: 2860, hours: 6, kind: 'access' } })).toBeNull();
    expect(trekLine({})).toBeNull();
  });

  it('copies ranges into the text version, and flags older plans', () => {
    const base = { title: 'T', summary: 'S', dailyPlan: [], permits: [] };
    const now = planToText({ ...base, costs: { range: { per_person: [90000, 120000], total: [180000, 240000] } } });
    expect(now).toContain('NPR 90,000–120,000 per person');
    const old = planToText({ ...base, costs: { per_person: 84350, total: 168700 } });
    expect(old).toContain('older plan');
  });
});
