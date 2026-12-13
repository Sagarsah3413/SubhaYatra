import { formatNprBand, formatUsdBand, parsePriceRange } from '../utils/price';

const DOLLAR = '$';

/**
 * Price band for a stay or restaurant: tier glyphs, the USD band, and (at
 * the larger size) an approximate NPR equivalent. One consistent look for
 * messy source data.
 *
 * @param {string} value  raw price_range from the API
 * @param {'night'|'person'} [per]  unit shown after the band
 * @param {'sm'|'md'} [size]
 */
export default function PriceTag({ value, per = 'night', size = 'sm', className = '' }) {
  const p = parsePriceRange(value);
  const text = size === 'md' ? 'text-[15px]' : 'text-[13px]';

  if (!p) {
    return <span className={`${text} text-surface-500 dark:text-slate-500 ${className}`}>Price not listed</span>;
  }

  const band = formatUsdBand(p);
  const nprBand = formatNprBand(p);
  const unit = per === 'person' ? 'per person' : 'per night';

  return (
    <span
      className={`inline-flex flex-wrap items-baseline gap-x-2 gap-y-0.5 ${text} ${className}`}
      title={nprBand ? `${band} ${unit} (${nprBand}, approximate)` : undefined}
    >
      {p.tier > 0 && (
        <span aria-label={p.label} className="font-semibold tracking-[0.04em]">
          <span className="text-navy-900 dark:text-white">{DOLLAR.repeat(p.tier)}</span>
          <span className="text-surface-400 dark:text-slate-600" aria-hidden="true">{DOLLAR.repeat(3 - p.tier)}</span>
        </span>
      )}
      {band && (
        <span className="font-medium text-navy-900 dark:text-white">
          {band} <span className="font-normal text-surface-600 dark:text-slate-400">{unit}</span>
        </span>
      )}
      {nprBand && size === 'md' && <span className="text-surface-500 dark:text-slate-500">{nprBand}</span>}
    </span>
  );
}
