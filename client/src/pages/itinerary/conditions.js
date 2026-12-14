/** Helpers for live road, weather and flight conditions (POST /api/conditions/check). */

const COPY = {
  blocked: { label: 'Road blocked', tone: 'crimson' },
  caution: { label: 'Check before you go', tone: 'amber' },
  clear: { label: 'No problems reported', tone: 'green' },
  // Road reports are missing or out of date, so silence does not mean the road is open.
  unknown: { label: 'Road status unknown', tone: 'neutral' },
};

/** { [day]: leg } for quick lookup from a day card. */
export const legsByDay = (result) => {
  const out = {};
  (result?.legs || []).forEach((leg) => { out[leg.day] = leg; });
  return out;
};

export const verdictCopy = (verdict) => COPY[verdict] || COPY.unknown;

export const ageText = (minutes) => {
  if (minutes === null || minutes === undefined) return 'Live data has not been fetched yet';
  if (minutes < 1) return 'Checked just now';
  if (minutes < 60) return `Checked ${minutes} min ago`;
  const h = Math.round(minutes / 60);
  if (h < 24) return `Checked ${h} h ago`;
  const d = Math.round(h / 24);
  return `Checked ${d} ${d === 1 ? 'day' : 'days'} ago`;
};

export const packUrl = (token, origin = window.location.origin) => (token ? `${origin}/trip/${token}` : null);
