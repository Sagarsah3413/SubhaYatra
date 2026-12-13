import { describe, expect, it } from 'vitest';
import {
  accessConfidenceLabel,
  buildWhyMatches,
  canShowPin,
  humanizeSeason,
  titleCase,
} from '../pages/explorer/explorerUtils';

describe('humanizeSeason', () => {
  it('groups consecutive months into ranges', () => {
    expect(humanizeSeason([3, 4, 5, 9, 10, 11])).toBe('Mar–May, Sep–Nov');
  });
  it('dedupes, sorts and drops invalid months', () => {
    expect(humanizeSeason([10, 0, 13, 10, 2])).toBe('Feb, Oct');
  });
  it('returns null when nothing usable', () => {
    expect(humanizeSeason([])).toBeNull();
    expect(humanizeSeason(null)).toBeNull();
    expect(humanizeSeason([42])).toBeNull();
  });
});

describe('titleCase', () => {
  it('capitalises each word and tolerates bad input', () => {
    expect(titleCase('kaski district')).toBe('Kaski District');
    expect(titleCase(undefined)).toBe('');
  });
});

describe('buildWhyMatches', () => {
  const dest = {
    season_months: [10, 11],
    difficulty: 'Moderate',
    access_type: 'Trek',
    province: 'Gandaki',
    district: 'kaski',
  };
  it('mentions the active month only when the destination is in season', () => {
    expect(buildWhyMatches(dest, { month: '10' })).toBe(
      'Good to visit in October · Moderate terrain · Trek access · In Gandaki, Kaski',
    );
    expect(buildWhyMatches(dest, { month: '6' })).not.toContain('June');
  });
  it('falls back to the general season window without a month filter', () => {
    expect(buildWhyMatches(dest)).toMatch(/^Best visited Oct–Nov/);
  });
  it('returns null for an empty record', () => {
    expect(buildWhyMatches({})).toBeNull();
  });
});

describe('accessConfidenceLabel / canShowPin', () => {
  it('keeps low-confidence warnings visible', () => {
    expect(accessConfidenceLabel('low').note).toBe('approximate · needs review');
    expect(accessConfidenceLabel(undefined).tier).toBe('unknown');
  });
  it('only pins verified numeric coordinates', () => {
    expect(canShowPin({ map_pin_allowed: true, latitude: 28.2, longitude: 83.9 })).toBe(true);
    expect(canShowPin({ map_pin_allowed: false, latitude: 28.2, longitude: 83.9 })).toBe(false);
    expect(canShowPin({ map_pin_allowed: true, latitude: '28.2', longitude: 83.9 })).toBe(false);
  });
});
