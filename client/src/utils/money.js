// Formatting for the planner's price ranges: [lo, hi] in Nepali rupees.

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

const nf = new Intl.NumberFormat('en-US', { maximumFractionDigits: 0 });

/** [3000, 6500] -> "NPR 3,000–6,500"; [2000, 2000] -> "NPR 2,000"; nothing -> "not listed". */
export function formatNprRange(range) {
  if (!Array.isArray(range) || range.length < 2) return 'not listed';
  const [lo, hi] = range.map(Number);
  if (!Number.isFinite(lo) || !Number.isFinite(hi)) return 'not listed';
  if (lo === hi) return `NPR ${nf.format(lo)}`;
  return `NPR ${nf.format(lo)}–${nf.format(hi)}`;
}

/** "2026-12" -> "Dec 2026". */
export function formatCheckedMonth(checked) {
  const m = /^(\d{4})-(\d{2})$/.exec(checked || '');
  if (!m) return '';
  return `${MONTHS[Number(m[2]) - 1]} ${m[1]}`;
}

/**
 * A plan cost: a [lo, hi] range, or a single number from a plan saved before
 * ranges existed (shown rounded to NPR 500 and flagged as legacy).
 */
export function formatCost(value) {
  if (Array.isArray(value)) return { text: formatNprRange(value), legacy: false };
  const n = Number(value);
  if (value === null || value === undefined || value === '' || !Number.isFinite(n)) {
    return { text: 'not listed', legacy: false };
  }
  return { text: `NPR ${nf.format(Math.round(n / 500) * 500)}`, legacy: true };
}

/** A source worth linking for travellers; our own estimates have no public page. */
export function sourceUrl(source) {
  if (!source || source.id === 'estimate' || !source.url) return null;
  return source.url;
}
