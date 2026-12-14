import { describe, expect, it } from 'vitest';
import { formatCost } from '../utils/money';

describe('formatCost', () => {
  it('formats a range', () => {
    expect(formatCost([90000, 120000])).toEqual({ text: 'NPR 90,000–120,000', legacy: false });
  });
  it('formatCost handles legacy number', () => {
    expect(formatCost(84350)).toEqual({ text: 'NPR 84,500', legacy: true });
  });
  it('handles missing values', () => {
    expect(formatCost(undefined)).toEqual({ text: 'not listed', legacy: false });
    expect(formatCost(0)).toEqual({ text: 'NPR 0', legacy: true });
  });
});
