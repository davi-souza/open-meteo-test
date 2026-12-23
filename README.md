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

Add `--plot` to save `weather.png` in the project directory:

```sh
docker compose run --rm weather python -m weather "London" "Paris" --plot
```

The image contains separate bar charts for temperature in Celsius, humidity, and wind speed in meters per second. The cities and values reflect the same filters and ordering as the CSV. Each run with `--plot` overwrites the image, including when no rows remain; without the flag, an existing image is left untouched. No graphical display is required.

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
