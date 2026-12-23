import { renderToStaticMarkup } from 'react-dom/server';
import { describe, expect, it } from 'vitest';
import App from './App';
import { buildRequest } from './weather';

describe('English interface', () => {
  it('renders the form and page copy in English', () => {
    const html = renderToStaticMarkup(<App />);
    expect(html).toContain('Choose cities');
    expect(html).toContain('One city per line');
    expect(html).toContain('Lisbon');
    expect(html).toContain('Consult data');
    expect(html).toContain('Current data provided by Open-Meteo');
  });

  it('reports validation errors in English', () => {
    expect(() => buildRequest(' ', {}, '', false)).toThrow(
      'Enter at least one city.',
    );
    expect(() =>
      buildRequest(
        'Paris',
        { min_temperature: '2', max_temperature: '1' },
        '',
        false,
      ),
    ).toThrow('The minimum cannot be greater than the maximum.');
    expect(() =>
      buildRequest('Paris', { min_temperature: 'NaN' }, '', false),
    ).toThrow('Enter valid numeric values.');
  });
});
