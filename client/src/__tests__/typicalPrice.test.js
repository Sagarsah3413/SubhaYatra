import { describe, expect, it } from 'vitest';
import { formatCheckedMonth, formatNprRange } from '../utils/money';

describe('formatNprRange', () => {
  it('formats a range with an en dash and thousands separators', () => {
    expect(formatNprRange([3000, 6500])).toBe('NPR 3,000–6,500');
  });
  it('collapses an equal range to one figure', () => {
    expect(formatNprRange([2000, 2000])).toBe('NPR 2,000');
  });
  it('says not listed when there is no range', () => {
    expect(formatNprRange(null)).toBe('not listed');
    expect(formatNprRange(undefined)).toBe('not listed');
    expect(formatNprRange([])).toBe('not listed');
  });
});

describe('formatCheckedMonth', () => {
  it('turns 2026-12 into Dec 2026', () => {
    expect(formatCheckedMonth('2026-12')).toBe('Dec 2026');
    expect(formatCheckedMonth(null)).toBe('');
  });
});
