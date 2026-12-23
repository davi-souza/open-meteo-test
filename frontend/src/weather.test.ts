import { describe, expect, it } from 'vitest';
import { buildRequest, toCsv } from './weather';

describe('weather request', () => {
  it('includes trimmed cities, filters and sort options', () => {
    expect(
      buildRequest(
        ' Paris\nNew York ',
        { min_temperature: '-5', max_humidity: '80' },
        'humidity',
        true,
      ),
    ).toEqual({
      cities: ['Paris', 'New York'],
      min_temperature: -5,
      max_humidity: 80,
      sort_by: 'humidity',
      descending: true,
    });
  });
  it('rejects empty cities and inverted ranges', () => {
    expect(() => buildRequest('  ', {}, '', false)).toThrow();
    expect(() =>
      buildRequest(
        'Paris',
        { min_temperature: '5', max_temperature: '1' },
        '',
        false,
      ),
    ).toThrow();
  });
});

describe('CSV export', () => {
  it('preserves columns, precision, and escapes city names', () => {
    expect(
      toCsv([
        {
          City: 'A, "B"',
          'Temperature (C)': 1.234,
          'Temperature (F)': 34.2212,
          'Humidity (%)': 50,
          'Wind Speed (m/s)': 1,
          'Wind Speed (mph)': 2.2369,
        },
      ]),
    ).toBe(
      'City,Temperature (C),Temperature (F),Humidity (%),Wind Speed (m/s),Wind Speed (mph)\r\n"A, ""B""",1.234,34.2212,50,1,2.2369\r\n',
    );
  });
  it('includes headers for an empty result', () => {
    expect(toCsv([])).toBe(
      'City,Temperature (C),Temperature (F),Humidity (%),Wind Speed (m/s),Wind Speed (mph)\r\n',
    );
  });
});
