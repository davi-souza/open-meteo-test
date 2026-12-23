import { type FormEvent, useEffect, useRef, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  buildRequest,
  type Filters,
  toCsv,
  type WeatherResponse,
  type WeatherRow,
} from './weather';

const metrics = [
  {
    name: 'Temperature',
    unit: '°C',
    field: 'temperature',
    key: 'Temperature (C)',
    color: '#e8794a',
  },
  {
    name: 'Humidity',
    unit: '%',
    field: 'humidity',
    key: 'Humidity (%)',
    color: '#478ec2',
  },
  {
    name: 'Wind',
    unit: 'm/s',
    field: 'wind_speed',
    key: 'Wind Speed (m/s)',
    color: '#529b83',
  },
] as const;

function Chart({
  title,
  unit,
  dataKey,
  color,
  data,
}: {
  title: string;
  unit: string;
  dataKey: keyof WeatherRow;
  color: string;
  data: WeatherRow[];
}) {
  return (
    <article className="chart-card">
      <div className="chart-title">
        <h3>{title}</h3>
        <span>{unit}</span>
      </div>
      <div className="chart">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
            data={data}
            margin={{ top: 10, right: 15, left: -15, bottom: 10 }}
          >
            <CartesianGrid
              strokeDasharray="3 3"
              vertical={false}
              stroke="#e6eae8"
            />
            <XAxis dataKey="City" tick={{ fontSize: 12 }} interval={0} />
            <YAxis tick={{ fontSize: 12 }} width={50} />
            <Tooltip />
            <Bar
              dataKey={dataKey}
              name={`${title} (${unit})`}
              fill={color}
              radius={[4, 4, 0, 0]}
            />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </article>
  );
}

export default function App() {
  const [cities, setCities] = useState('');
  const [filters, setFilters] = useState<Filters>({});
  const [sortBy, setSortBy] = useState('');
  const [descending, setDescending] = useState(false);
  const [result, setResult] = useState<WeatherResponse | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const resultsRef = useRef<HTMLElement>(null);

  useEffect(() => {
    if (result) {
      const reducedMotion = window.matchMedia(
        '(prefers-reduced-motion: reduce)',
      ).matches;
      resultsRef.current?.scrollIntoView({
        block: 'start',
        behavior: reducedMotion ? 'instant' : 'smooth',
      });
    }
  }, [result]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError('');
    setResult(null);
    try {
      const body = buildRequest(cities, filters, sortBy, descending);
      setLoading(true);
      const response = await fetch('/weather', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });
      if (!response.ok)
        throw new Error(
          `Could not retrieve weather data (HTTP ${response.status}).`,
        );
      setResult((await response.json()) as WeatherResponse);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Could not retrieve weather data.',
      );
    } finally {
      setLoading(false);
    }
  }

  function download() {
    if (!result) return;
    const url = URL.createObjectURL(
      new Blob([toCsv(result.data)], { type: 'text/csv;charset=utf-8' }),
    );
    const link = document.createElement('a');
    link.href = url;
    link.download = 'weather.csv';
    link.click();
    URL.revokeObjectURL(url);
  }

  return (
    <main className="container">
      <header>
        <div className="eyebrow">
          WEATHER DATA <span> / </span> DASHBOARD
        </div>
        <h1>Weather, in perspective.</h1>
        <p>Explore current conditions and compare data across cities.</p>
      </header>
      <section className="panel">
        <div className="section-heading">
          <div>
            <span className="step">01 / QUERY</span>
            <h2>Choose cities</h2>
          </div>
          <p>One city per line</p>
        </div>
        <form onSubmit={submit}>
          <label htmlFor="cities">Cities</label>
          <textarea
            id="cities"
            rows={4}
            placeholder={'São Paulo\nLisbon\nTokyo'}
            value={cities}
            onChange={(e) => setCities(e.target.value)}
            required
          />
          <div className="filter-heading">
            <h3>
              Filters <span>optional</span>
            </h3>
            <p>Set ranges for the results.</p>
          </div>
          <div className="filters">
            {metrics.map((metric) => (
              <fieldset key={metric.field}>
                <legend>
                  {metric.name} <span>({metric.unit})</span>
                </legend>
                <div className="range">
                  {(['min', 'max'] as const).map((bound) => {
                    const key = `${bound}_${metric.field}`;
                    return (
                      <label key={key}>
                        {bound === 'min' ? 'Minimum' : 'Maximum'}
                        <input
                          type="number"
                          step="any"
                          placeholder="—"
                          value={filters[key] ?? ''}
                          onChange={(e) =>
                            setFilters({ ...filters, [key]: e.target.value })
                          }
                        />
                      </label>
                    );
                  })}
                </div>
              </fieldset>
            ))}
          </div>
          <div className="actions">
            <div className="sort">
              <label htmlFor="sort">Sort by</label>
              <select
                id="sort"
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value)}
              >
                <option value="">Input order</option>
                <option value="temperature">Temperature</option>
                <option value="humidity">Humidity</option>
                <option value="wind-speed">Wind</option>
              </select>
              <label className="check">
                <input
                  type="checkbox"
                  checked={descending}
                  disabled={!sortBy}
                  onChange={(e) => setDescending(e.target.checked)}
                />{' '}
                Descending
              </label>
            </div>
            <button type="submit" disabled={loading}>
              {loading ? 'Loading...' : 'Consult data →'}
            </button>
          </div>
        </form>
        {error && (
          <p className="message error" role="alert">
            {error}
          </p>
        )}
      </section>
      {result && (
        <section className="results" ref={resultsRef}>
          <div className="section-heading">
            <div>
              <span className="step">02 / RESULTS</span>
              <h2>Conditions by city</h2>
            </div>
            <p>
              {result.data.length}{' '}
              {result.data.length === 1 ? 'city found' : 'cities found'}
            </p>
          </div>
          {result.errors.length > 0 && (
            <div className="message error" role="alert">
              <strong>Could not retrieve data for:</strong>
              <ul>
                {result.errors.map((item, i) => (
                  // biome-ignore lint/suspicious/noArrayIndexKey: Duplicate city errors are possible and this list has no state.
                  <li key={i}>
                    {item.city}: {item.error}
                  </li>
                ))}
              </ul>
            </div>
          )}
          {result.data.length > 0 ? (
            <div className="charts">
              {metrics.map((m) => (
                <Chart
                  key={m.field}
                  title={m.name}
                  unit={m.unit}
                  dataKey={m.key}
                  color={m.color}
                  data={result.data}
                />
              ))}
            </div>
          ) : (
            <p className="empty">No results found for this query.</p>
          )}
          <div className="download">
            <div>
              <h3>Take your data with you</h3>
              <p>Download the results of this query as a CSV file.</p>
            </div>
            <button type="button" className="secondary" onClick={download}>
              ↓ &nbsp;Download CSV
            </button>
          </div>
        </section>
      )}
      <footer>Current data provided by Open-Meteo.</footer>
    </main>
  );
}
