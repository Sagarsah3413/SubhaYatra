import { describe, it, expect } from 'vitest';
import { legsByDay, verdictCopy, ageText, packUrl } from '../pages/itinerary/conditions';

const result = {
  verdict: 'blocked',
  legs: [
    { day: 1, verdict: 'blocked', alerts: [{ effect: 'blocked', note: 'road blocked', url: 'https://x' }] },
    { day: 5, verdict: 'clear', alerts: [] },
  ],
  suggestions: ['Day 1: fly instead.'],
  data_age_minutes: 42,
};

describe('conditions helpers', () => {
  it('indexes legs by day', () => {
    const m = legsByDay(result);
    expect(m[1].verdict).toBe('blocked');
    expect(m[5].verdict).toBe('clear');
    expect(m[2]).toBeUndefined();
    expect(legsByDay(null)).toEqual({});
  });

  it('gives plain-language copy for each verdict', () => {
    expect(verdictCopy('blocked').label).toBe('Road blocked');
    expect(verdictCopy('caution').label).toBe('Check before you go');
    expect(verdictCopy('clear').label).toBe('No problems reported');
    expect(verdictCopy('unknown').label).toBe('Road status unknown');
    expect(verdictCopy('unknown').tone).toBe('neutral');
    expect(verdictCopy('weird').label).toBe('Road status unknown');
  });

  it('describes data age', () => {
    expect(ageText(null)).toBe('Live data has not been fetched yet');
    expect(ageText(0)).toBe('Checked just now');
    expect(ageText(42)).toBe('Checked 42 min ago');
    expect(ageText(185)).toBe('Checked 3 h ago');
    expect(ageText(60 * 30)).toBe('Checked 1 day ago');
  });

  it('builds the trip pack URL', () => {
    expect(packUrl('abc_123', 'https://site.test')).toBe('https://site.test/trip/abc_123');
    expect(packUrl(null, 'https://site.test')).toBeNull();
  });
});
