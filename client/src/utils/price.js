/**
 * Normalises the dataset's free-text price bands into one shape.
 *
 * The seed data mixes formats — "Low (~$10–20)", "Low: $12–$25",
 * "High (~$90+)", "Medium (~$35-60)", "Price not available" — so every
 * surface parses through here instead of printing the raw string.
 */

// Indicative conversion used only for the "≈ NPR" hint next to USD bands.
// Kept fixed and labelled approximate on purpose: the bands themselves are
// estimates, so a live rate would add false precision.
export const NPR_PER_USD = 133;

const TIERS = [
  { re: /^\s*(low|budget|cheap)/i, tier: 1, label: 'Budget' },
  { re: /^\s*(mid|medium|moderate)/i, tier: 2, label: 'Mid-range' },
  { re: /^\s*(high|luxury|expensive|premium)/i, tier: 3, label: 'Upscale' },
];

/**
 * @param {string|null|undefined} raw
 * @returns {{tier:0|1|2|3,label:string,min:number|null,max:number|null,openEnded:boolean}|null}
 *   null when there is no usable price information.
 */
export function parsePriceRange(raw) {
  if (!raw || typeof raw !== 'string') return null;
  const text = raw.trim();
  if (!text || /not\s+available|n\/a|unknown/i.test(text)) return null;

  const match = TIERS.find((t) => t.re.test(text));
  const nums = (text.match(/\d+(?:\.\d+)?/g) || []).map(Number);
  const openEnded = /\+/.test(text) || nums.length === 1;
  const min = nums.length ? nums[0] : null;
  const max = nums.length > 1 ? nums[1] : null;

  if (!match && min === null) return null;
  return {
    tier: match ? match.tier : 0,
    label: match ? match.label : 'Price',
    min,
    max,
    openEnded,
  };
}

const usd = (n) => `$${Math.round(n)}`;
const npr = (n) => Math.round((n * NPR_PER_USD) / 100) * 100;

/** "$12–25" / "$90+" / null */
export function formatUsdBand(p) {
  if (!p || p.min === null) return null;
  if (p.max !== null) return `${usd(p.min)}–${Math.round(p.max)}`;
  return `${usd(p.min)}+`;
}

/** "≈ NPR 1,600–3,300" / "≈ NPR 12,000+" / null */
export function formatNprBand(p) {
  if (!p || p.min === null) return null;
  const fmt = (n) => npr(n).toLocaleString('en-US');
  if (p.max !== null) return `≈ NPR ${fmt(p.min)}–${fmt(p.max)}`;
  return `≈ NPR ${fmt(p.min)}+`;
}
