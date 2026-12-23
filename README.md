# Weather Data Scraping

A small CLI that fetches the latest current conditions available from Open-Meteo for a list of cities and writes `weather_data.csv`. It uses Open-Meteo's first geocoding match for each input; add a region or country to the city name to narrow the search. Current conditions come from weather models, not necessarily live measurements.

## Branches

- `main` contains the required exercise implementation.
- `feat/cli-plot` adds optional Matplotlib charts saved as a PNG by the CLI.
- `feat/ui-impl` adds a FastAPI backend and a web interface with charts and CSV download.

Switch to either feature branch with `git switch <branch-name>` and see its README for instructions.

## Requirements

Docker and Docker Compose. Python and packages run inside the container. The image uses Python 3.14.10 and Alpine 3.25; `requirements.txt` pins both direct and transitive Python dependencies.

## Run

```sh
docker compose build
docker compose run --rm weather python -m weather \
  "Paris" "Rome" "New York" "Tokyo" "London" \
  "Lisbon" "Fortaleza" "Berlin" "Sydney" "Cape Town"
```

The file `weather_data.csv` is written in the project directory and overwritten on each run. Its contents are also displayed as an aligned table in the terminal. Its columns are `City`, `Temperature (C)`, `Temperature (F)`, `Humidity (%)`, `Wind Speed (m/s)`, and `Wind Speed (mph)`, in that order. Numeric values are written with at most two decimal places. Conversions are performed after the API data is loaded into a pandas DataFrame. Filtering and sorting use the values before output formatting. Rows retain input order unless sorted.

The table is sent to standard output, so append `> results.txt` to the command to save it separately. The row count and errors are sent to standard error. The redirected output is an aligned table, not CSV; `weather_data.csv` remains the CSV file.

Filters are inclusive and use Celsius, meters per second, and percent. Combine any minimum and maximum filters:

```sh
docker compose run --rm weather python -m weather "London" "Paris" \
  --min-temperature 10 --max-wind-speed 8 --min-humidity 30 \
  --sort-by temperature --descending
```

Available filter pairs are `--min-temperature` / `--max-temperature`, `--min-wind-speed` / `--max-wind-speed`, and `--min-humidity` / `--max-humidity`. `--sort-by` accepts `temperature`, `wind-speed`, or `humidity`; sorting is ascending unless `--descending` is supplied. Run `docker compose run --rm weather python -m weather --help` for usage.

Each city is resolved and then queried for current weather. Up to 10 cities are processed concurrently using `asyncio` and threads for the synchronous `requests` calls. A failed city is reported on standard error; successful cities are still written to the CSV and the command exits with status 1. If every city fails, the CSV contains headers only. An empty result after filtering is also written with headers, and exits successfully if no city failed.

## Tests

```sh
docker compose run --rm weather python -m unittest discover -s tests -v
```

The tests mock the API, so they do not depend on network availability.

## Lint and formatting

Ruff is installed in the Docker image. After changing dependencies, rebuild it with
`docker compose build`. Run the linter and formatter inside the container:

```sh
docker compose run --rm weather ruff check --select I --fix .
docker compose run --rm weather ruff format .
docker compose run --rm weather ruff check .
```

The first command automatically sorts imports; `ruff format` does not sort them.
To apply available lint fixes, run `docker compose run --rm weather ruff check --fix .`.
To check formatting without changing files, run
`docker compose run --rm weather ruff format --check .`.

## HTTP API

Start the API with Docker Compose:

```sh
docker compose up --build api
```

Send a `POST` request to `http://localhost:8000/weather` with a JSON body. The required `cities` array contains one or more nonblank city names. Optional fields use the CLI's units and rules: `min_temperature`, `max_temperature`, `min_wind_speed`, `max_wind_speed`, `min_humidity`, `max_humidity`, `sort_by` (`temperature`, `wind-speed`, or `humidity`), and `descending` (requires `sort_by`). Minimums and maximums are inclusive and each minimum must not exceed its maximum.

```sh
curl -X POST http://localhost:8000/weather \
  -H 'Content-Type: application/json' \
  -d '{"cities":["Paris","Rome","New York","Tokyo","London","Lisboa","Fortaleza"]}'
```

The JSON response contains `data`, an array of records with the same columns as the CSV, and `errors`, an array of objects with `city` and `error`. Values are JSON numbers and are not rounded to the CSV's two-decimal display. The API returns HTTP 200 for partial or complete city lookup failures, preserving successful records and reporting each failure in `errors`. Invalid input returns HTTP 422. API requests do not write `weather_data.csv`.

## Web interface

Start the interface and API with Docker Compose:

```sh
docker compose up --build frontend
```

Open http://localhost:5173. Enter one city per line, optionally set filters and sorting, and submit the form. The page displays temperature, humidity, and wind speed for successful results and reports individual city failures. Download the response as a CSV using the button below the charts; the CSV is generated in the browser and contains all six API columns without rounding. An empty result produces a CSV with headers only. The frontend development server proxies API requests to the `api` service.

Frontend checks also run in Docker:

```sh
docker compose run --rm frontend npm test
docker compose run --rm frontend npm run build
```


## Frontend lint and formatting

Biome checks the frontend's TypeScript, JSX, CSS, JSON, and HTML. Rebuild the
frontend image after dependency changes, then run the checks inside Docker:

```sh
docker compose build frontend
docker compose run --rm --no-deps frontend npm run check
```

To format the frontend files in the project directory, mount them into the
container and run the formatter installed in the image:

```sh
docker compose run --rm --no-deps -v "$PWD/frontend:/workspace" -w /workspace frontend /app/node_modules/.bin/biome format --write .
```

Run `biome check --write .` in the same way to also apply safe lint fixes and
organize imports. The `lint` and `format` npm scripts are available in the
frontend container as well.
