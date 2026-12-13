import { describe, expect, it } from 'vitest';
import { formatNprBand, formatUsdBand, parsePriceRange } from '../utils/price';

describe('parsePriceRange', () => {
  it('reads both dataset formats', () => {
    expect(parsePriceRange('Low (~$10–20)')).toMatchObject({ tier: 1, min: 10, max: 20 });
    expect(parsePriceRange('Low: $12–$25')).toMatchObject({ tier: 1, min: 12, max: 25 });
    expect(parsePriceRange('Mid: $25–$45')).toMatchObject({ tier: 2, label: 'Mid-range' });
    expect(parsePriceRange('Medium (~$35-60)')).toMatchObject({ tier: 2, min: 35, max: 60 });
  });
  it('handles open-ended bands', () => {
    expect(parsePriceRange('High (~$90+)')).toMatchObject({ tier: 3, min: 90, max: null, openEnded: true });
  });
  it('returns null when no price is known', () => {
    expect(parsePriceRange('Price not available')).toBeNull();
    expect(parsePriceRange('')).toBeNull();
    expect(parsePriceRange(null)).toBeNull();
  });
  it('tolerates mojibake dashes from the CSV', () => {
    expect(parsePriceRange('Low (~$10�20)')).toMatchObject({ min: 10, max: 20 });
  });
});

describe('formatters', () => {
  it('formats USD and approximate NPR bands', () => {
    const p = parsePriceRange('Low: $12–$25');
    expect(formatUsdBand(p)).toBe('$12–25');
    expect(formatNprBand(p)).toBe('≈ NPR 1,600–3,300');
    expect(formatUsdBand(parsePriceRange('High (~$90+)'))).toBe('$90+');
  });
});
