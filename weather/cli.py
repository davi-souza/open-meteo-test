"""Command-line interface for the weather CSV."""

import argparse
import asyncio
import math
import sys
from pathlib import Path

from weather.open_meteo import fetch_cities
from weather.processing import prepare

OUTPUT = Path("weather_data.csv")
FIELDS = {
    "temperature": "temperature_c",
    "wind-speed": "wind_speed_ms",
    "humidity": "humidity_percent",
}


def finite_number(value: str) -> float:
    try:
        result = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Expected a number") from exc
    if not math.isfinite(result):
        raise argparse.ArgumentTypeError("Expected a finite number")
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Save current weather for cities to weather_data.csv."
    )

    parser.add_argument(
        "cities", nargs="+", help="City names, optionally including region or country"
    )
    parser.add_argument("--sort-by", choices=FIELDS, help="Field to sort by")
    parser.add_argument(
        "--plot", action="store_true", help="Save graphs to weather.png"
    )
    parser.add_argument(
        "--descending", action="store_true", help="Sort in descending order"
    )

    for name in FIELDS:
        parser.add_argument(f"--min-{name}", type=finite_number)
        parser.add_argument(f"--max-{name}", type=finite_number)

    args = parser.parse_args(argv)

    if any(not city.strip() for city in args.cities):
        parser.error("City names cannot be empty")

    if args.descending and not args.sort_by:
        parser.error("--descending requires --sort-by")

    filters = {}
    for name, column in FIELDS.items():
        minimum = getattr(args, f"min_{name.replace('-', '_')}")
        maximum = getattr(args, f"max_{name.replace('-', '_')}")
        if minimum is not None and maximum is not None and minimum > maximum:
            parser.error(f"--min-{name} cannot exceed --max-{name}")
        filters[column] = (minimum, maximum)

    rows, errors = asyncio.run(fetch_cities([city.strip() for city in args.cities]))
    result = prepare(rows, filters, FIELDS.get(args.sort_by), args.descending)

    try:
        result.to_csv(OUTPUT, index=False, float_format="%.2f")
    except OSError as exc:
        print(f"Could not write {OUTPUT}: {exc}", file=sys.stderr)
        return 1

    for city, error in errors:
        print(f"{city}: {error}", file=sys.stderr)

    print(result.to_string(index=False, float_format=lambda value: f"{value:.2f}"))
    print(f"Wrote {len(result)} row(s) to {OUTPUT}", file=sys.stderr)

    if args.plot:
        from weather.plot import save_plot

        try:
            save_plot(result, Path("weather.png"))
        except OSError as exc:
            print(f"Could not write weather.png: {exc}", file=sys.stderr)
            return 1
        print("Wrote weather.png", file=sys.stderr)

    return 1 if errors else 0
