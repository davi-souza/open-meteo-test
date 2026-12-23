export type WeatherRow = {
  City: string;
  'Temperature (C)': number;
  'Temperature (F)': number;
  'Humidity (%)': number;
  'Wind Speed (m/s)': number;
  'Wind Speed (mph)': number;
};
export type WeatherResponse = {
  data: WeatherRow[];
  errors: { city: string; error: string }[];
};
export type Filters = Record<string, string>;

export function buildRequest(
  citiesText: string,
  filters: Filters,
  sortBy: string,
  descending: boolean,
) {
  const cities = citiesText
    .split('\n')
    .map((city) => city.trim())
    .filter(Boolean);
  if (!cities.length) throw new Error('Enter at least one city.');
  const options: Record<string, number | string | boolean> = {};
  for (const [key, value] of Object.entries(filters)) {
    if (value !== '') {
      const number = Number(value);
      if (!Number.isFinite(number))
        throw new Error('Enter valid numeric values.');
      options[key] = number;
    }
  }
  for (const field of ['temperature', 'humidity', 'wind_speed']) {
    const min = options[`min_${field}`];
    const max = options[`max_${field}`];
    if (typeof min === 'number' && typeof max === 'number' && min > max) {
      throw new Error('The minimum cannot be greater than the maximum.');
    }
  }
  if (sortBy) {
    options.sort_by = sortBy;
    options.descending = descending;
  }
  return { cities, ...options };
}

const columns: (keyof WeatherRow)[] = [
  'City',
  'Temperature (C)',
  'Temperature (F)',
  'Humidity (%)',
  'Wind Speed (m/s)',
  'Wind Speed (mph)',
];
export function toCsv(rows: WeatherRow[]) {
  const escapeCsv = (value: string | number) => {
    const text = String(value);
    return /[",\r\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
  };
  return [
    columns.join(','),
    ...rows.map((row) =>
      columns.map((column) => escapeCsv(row[column])).join(','),
    ),
    '',
  ].join('\r\n');
}
