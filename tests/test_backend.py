import unittest
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from weather.api import app


class BackendTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.rows = [
            {
                "city": "A",
                "temperature_c": 0,
                "wind_speed_ms": 10,
                "humidity_percent": 40,
            },
            {
                "city": "B",
                "temperature_c": 20,
                "wind_speed_ms": 1,
                "humidity_percent": 80,
            },
        ]

    def test_cities_are_required_and_validated(self):
        for payload in ({}, {"cities": []}, {"cities": [" "]}):
            with self.subTest(payload=payload):
                self.assertEqual(
                    self.client.post("/weather", json=payload).status_code, 422
                )

    def test_filters_sorting_and_conversions(self):
        with patch(
            "weather.api.fetch_cities", new=AsyncMock(return_value=(self.rows, []))
        ) as fetch:
            response = self.client.post(
                "/weather",
                json={
                    "cities": [" A ", "B"],
                    "min_humidity": 30,
                    "max_humidity": 90,
                    "min_temperature": -1,
                    "max_temperature": 21,
                    "min_wind_speed": 0,
                    "max_wind_speed": 11,
                    "sort_by": "temperature",
                    "descending": True,
                },
            )
        self.assertEqual(response.status_code, 200)
        fetch.assert_awaited_once_with(["A", "B"])
        data = response.json()["data"]
        self.assertEqual([row["City"] for row in data], ["B", "A"])
        self.assertEqual(data[0]["Temperature (F)"], 68)
        self.assertAlmostEqual(data[1]["Wind Speed (mph)"], 22.369362920544)

    def test_invalid_options_are_rejected(self):
        for options in (
            {"sort_by": "invalid"},
            {"descending": True},
            {"min_temperature": 2, "max_temperature": 1},
            {"min_wind_speed": 2, "max_wind_speed": 1},
            {"min_humidity": 2, "max_humidity": 1},
            {"min_temperature": "NaN"},
        ):
            with self.subTest(options=options):
                self.assertEqual(
                    self.client.post(
                        "/weather", json={"cities": ["A"], **options}
                    ).status_code,
                    422,
                )

    def test_filter_can_produce_empty_result(self):
        with patch(
            "weather.api.fetch_cities", new=AsyncMock(return_value=(self.rows, []))
        ):
            response = self.client.post(
                "/weather", json={"cities": ["A"], "min_temperature": 100}
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data"], [])

    def test_partial_and_total_failure_are_reported(self):
        for rows in (self.rows[:1], []):
            with self.subTest(rows=rows):
                with patch(
                    "weather.api.fetch_cities",
                    new=AsyncMock(return_value=(rows, [("bad", "not found")])),
                ):
                    response = self.client.post(
                        "/weather", json={"cities": ["A", "bad"]}
                    )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(len(response.json()["data"]), len(rows))
                self.assertEqual(
                    response.json()["errors"], [{"city": "bad", "error": "not found"}]
                )
