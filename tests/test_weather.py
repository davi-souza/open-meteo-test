import asyncio
import contextlib
import csv
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import pandas as pd

from weather import cli, open_meteo, processing

EXPECTED_COLUMNS = [
    "City",
    "Temperature (C)",
    "Temperature (F)",
    "Humidity (%)",
    "Wind Speed (m/s)",
    "Wind Speed (mph)",
]


class ProcessingTests(unittest.TestCase):
    def test_converts_filters_and_sorts(self):
        rows = [
            {
                "city": "A",
                "region": "",
                "country": "X",
                "time": "2026-01-01T12:00",
                "temperature_c": 0,
                "wind_speed_ms": 10,
                "humidity_percent": 40,
            },
            {
                "city": "B",
                "region": "",
                "country": "Y",
                "time": "2026-01-01T12:00",
                "temperature_c": 20,
                "wind_speed_ms": 1,
                "humidity_percent": 80,
            },
        ]
        result = processing.prepare(
            rows, {"humidity_percent": (30, 90)}, "temperature_c", True
        )
        self.assertEqual(result.columns.tolist(), EXPECTED_COLUMNS)
        self.assertEqual(result["City"].tolist(), ["B", "A"])
        self.assertEqual(result["Temperature (F)"].tolist(), [68, 32])
        self.assertEqual(result["Humidity (%)"].tolist(), [80, 40])
        self.assertEqual(result["Wind Speed (m/s)"].tolist(), [1, 10])
        self.assertAlmostEqual(result["Wind Speed (mph)"].iloc[1], 22.36936, places=4)
        self.assertEqual(
            len(processing.prepare(rows, {"temperature_c": (1, None)}, None, False)), 1
        )

    def test_empty_result_has_headers(self):
        self.assertEqual(
            processing.prepare([], {}, None, False).columns.tolist(), EXPECTED_COLUMNS
        )


class ApiTests(unittest.TestCase):
    def test_requests_first_location_and_current_conditions(self):
        location = {
            "name": "London",
            "admin1": "England",
            "country": "United Kingdom",
            "latitude": 51.5,
            "longitude": -0.1,
        }
        current = {
            "time": "2026-01-01T12:00",
            "temperature_2m": 10,
            "relative_humidity_2m": 70,
            "wind_speed_10m": 2,
        }
        responses = [
            Mock(**{"json.return_value": {"results": [location]}}),
            Mock(**{"json.return_value": {"current": current}}),
        ]
        with patch("weather.open_meteo.requests.get", side_effect=responses) as get:
            row = open_meteo.fetch_city("London")
        self.assertEqual(row["temperature_c"], 10)
        self.assertEqual(row["region"], "England")
        self.assertEqual(row["time"], current["time"])
        self.assertEqual(
            get.call_args_list[1].kwargs["params"]["wind_speed_unit"], "ms"
        )

    def test_missing_location_and_invalid_weather_are_errors(self):
        with (
            patch(
                "weather.open_meteo.requests.get",
                return_value=Mock(**{"json.return_value": {}}),
            ),
            self.assertRaises(open_meteo.CityError),
        ):
            open_meteo.fetch_city("Missing")
        responses = [
            Mock(
                **{
                    "json.return_value": {
                        "results": [{"name": "X", "latitude": 1, "longitude": 2}]
                    }
                }
            ),
            Mock(**{"json.return_value": {"current": {"time": "bad"}}}),
        ]
        with (
            patch("weather.open_meteo.requests.get", side_effect=responses),
            self.assertRaises(open_meteo.CityError),
        ):
            open_meteo.fetch_city("X")

    def test_partial_failure_preserves_successes(self):
        def fetch(city):
            if city == "bad":
                raise open_meteo.CityError("not found")
            return {"city": city}

        with patch("weather.open_meteo.fetch_city", side_effect=fetch):
            rows, errors = asyncio.run(open_meteo.fetch_cities(["good", "bad"]))
        self.assertEqual(rows, [{"city": "good"}])
        self.assertEqual(errors, [("bad", "not found")])


class CliTests(unittest.TestCase):
    def test_plot_writes_png_and_replaces_previous_image(self):
        async def fake_fetch(cities):
            return [
                {
                    "city": "A",
                    "temperature_c": 10,
                    "humidity_percent": 60,
                    "wind_speed_ms": 3,
                },
                {
                    "city": "B",
                    "temperature_c": 20,
                    "humidity_percent": 80,
                    "wind_speed_ms": 5,
                },
            ], []

        with (
            tempfile.TemporaryDirectory() as directory,
            contextlib.chdir(directory),
            patch("weather.cli.fetch_cities", side_effect=fake_fetch),
            contextlib.redirect_stdout(io.StringIO()) as output,
            contextlib.redirect_stderr(io.StringIO()) as errors,
        ):
            Path("weather.png").write_bytes(b"old image")
            self.assertEqual(
                cli.main(["A", "B", "--plot", "--min-temperature", "15"]), 0
            )
            self.assertTrue(
                Path("weather.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
            )
            result = pd.read_csv("weather_data.csv")
            self.assertEqual(result["City"].tolist(), ["B"])
            lines = output.getvalue().splitlines()
            self.assertEqual(len(lines), 2)
            self.assertTrue(all(column in lines[0] for column in EXPECTED_COLUMNS))
            self.assertEqual(lines[1].split()[0], "B")
            self.assertEqual(
                errors.getvalue(),
                "Wrote 1 row(s) to weather_data.csv\nWrote weather.png\n",
            )

    def test_without_plot_leaves_existing_image_untouched(self):
        async def fake_fetch(cities):
            return [], []

        with (
            tempfile.TemporaryDirectory() as directory,
            contextlib.chdir(directory),
            patch("weather.cli.fetch_cities", side_effect=fake_fetch),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            Path("weather.png").write_bytes(b"old image")
            self.assertEqual(cli.main(["A"]), 0)
            self.assertEqual(Path("weather.png").read_bytes(), b"old image")

    def test_plot_with_no_results_replaces_previous_image(self):
        async def fake_fetch(cities):
            return [], []

        with (
            tempfile.TemporaryDirectory() as directory,
            contextlib.chdir(directory),
            patch("weather.cli.fetch_cities", side_effect=fake_fetch),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            Path("weather.png").write_bytes(b"old image")
            self.assertEqual(cli.main(["A", "--plot"]), 0)
            self.assertTrue(
                Path("weather.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
            )

    def test_plot_write_error_is_reported(self):
        async def fake_fetch(cities):
            return [], []

        with (
            tempfile.TemporaryDirectory() as directory,
            contextlib.chdir(directory),
            patch("weather.cli.fetch_cities", side_effect=fake_fetch),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()) as errors,
        ):
            Path("weather.png").mkdir()
            self.assertEqual(cli.main(["A", "--plot"]), 1)
            self.assertIn("Could not write weather.png", errors.getvalue())
            self.assertTrue(Path("weather_data.csv").exists())

    def test_writes_default_csv_filename(self):
        async def fake_fetch(cities):
            return [], []

        with (
            tempfile.TemporaryDirectory() as directory,
            contextlib.chdir(directory),
            patch("weather.cli.fetch_cities", side_effect=fake_fetch),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            self.assertEqual(cli.main(["London"]), 0)
            self.assertTrue(Path("weather_data.csv").is_file())

    def test_csv_rounds_all_numeric_columns_to_two_decimal_places(self):
        row = {
            "city": "A",
            "region": "",
            "country": "X",
            "time": "2026-01-01T12:00",
            "temperature_c": 8.9123,
            "wind_speed_ms": 3.6123,
            "humidity_percent": 68.1234,
        }

        async def fake_fetch(cities):
            return [row], []

        with (
            tempfile.TemporaryDirectory() as directory,
            patch("weather.cli.fetch_cities", side_effect=fake_fetch),
            patch("weather.cli.OUTPUT", Path(directory) / "weather_data.csv"),
            contextlib.redirect_stdout(io.StringIO()) as output,
            contextlib.redirect_stderr(io.StringIO()) as errors,
        ):
            self.assertEqual(cli.main(["A"]), 0)
            with (Path(directory) / "weather_data.csv").open(newline="") as file:
                result = list(csv.reader(file))
        self.assertEqual(result[0], EXPECTED_COLUMNS)
        self.assertEqual(result[1], ["A", "8.91", "48.04", "68.12", "3.61", "8.08"])
        lines = output.getvalue().splitlines()
        self.assertTrue(all(column in lines[0] for column in EXPECTED_COLUMNS))
        self.assertEqual(lines[1].split(), result[1])
        self.assertEqual(len(lines), 2)
        self.assertEqual(
            errors.getvalue(), f"Wrote 1 row(s) to {directory}/weather_data.csv\n"
        )

    def test_empty_result_is_shown_in_terminal(self):
        async def fake_fetch(cities):
            return [], []

        with (
            tempfile.TemporaryDirectory() as directory,
            patch("weather.cli.fetch_cities", side_effect=fake_fetch),
            patch("weather.cli.OUTPUT", Path(directory) / "weather_data.csv"),
            contextlib.redirect_stdout(io.StringIO()) as output,
        ):
            self.assertEqual(cli.main(["A"]), 0)
        self.assertTrue(all(column in output.getvalue() for column in EXPECTED_COLUMNS))

    def test_partial_failure_writes_csv_and_exits_nonzero(self):
        row = {
            "city": "A",
            "region": "",
            "country": "X",
            "time": "2026-01-01T12:00",
            "temperature_c": 0,
            "wind_speed_ms": 10,
            "humidity_percent": 40,
        }

        async def fake_fetch(cities):
            return [row], [("bad", "not found")]

        with (
            tempfile.TemporaryDirectory() as directory,
            patch("weather.cli.fetch_cities", side_effect=fake_fetch),
            patch("weather.cli.OUTPUT", Path(directory) / "weather_data.csv"),
            contextlib.redirect_stdout(io.StringIO()) as output,
            contextlib.redirect_stderr(io.StringIO()) as errors,
        ):
            self.assertEqual(cli.main(["A", "bad"]), 1)
            result = pd.read_csv(Path(directory) / "weather_data.csv")
            self.assertEqual(result.columns.tolist(), EXPECTED_COLUMNS)
            self.assertEqual(result["City"].tolist(), ["A"])
            self.assertEqual(len(output.getvalue().splitlines()), 2)
            self.assertEqual(
                errors.getvalue(),
                f"bad: not found\nWrote 1 row(s) to {directory}/weather_data.csv\n",
            )

    def test_inverted_range_is_rejected(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            cli.main(["A", "--min-temperature", "10", "--max-temperature", "2"])
