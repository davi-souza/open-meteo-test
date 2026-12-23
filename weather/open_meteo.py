"""Open-Meteo integration, independent of the command-line interface."""

import asyncio
from datetime import datetime
from typing import Annotated

import requests
from pydantic import BaseModel, Field, FiniteFloat, ValidationError, field_validator

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
MAX_CONCURRENT_CITIES = 10
TIMEOUT_SECONDS = 15


class CityError(Exception):
    """A city could not be resolved or its weather could not be retrieved."""


class Location(BaseModel):
    name: str
    admin1: str | None = None
    country: str | None = None
    latitude: Annotated[FiniteFloat, Field(ge=-90, le=90)]
    longitude: Annotated[FiniteFloat, Field(ge=-180, le=180)]


class GeocodingResponse(BaseModel):
    results: list[Location] = []


class CurrentWeather(BaseModel):
    time: str
    temperature_2m: FiniteFloat
    relative_humidity_2m: Annotated[FiniteFloat, Field(ge=0, le=100)]
    wind_speed_10m: Annotated[FiniteFloat, Field(ge=0)]

    @field_validator("time")
    @classmethod
    def validate_time(cls, value: str) -> str:
        datetime.fromisoformat(value)
        return value


class ForecastResponse(BaseModel):
    current: CurrentWeather


def fetch_city(city: str) -> dict:
    """Resolve the first matching location and fetch its current conditions."""
    try:
        response = requests.get(
            GEOCODING_URL,
            params={"name": city, "count": 1, "language": "en"},
            timeout=TIMEOUT_SECONDS,
        )
        response.raise_for_status()

        locations = GeocodingResponse.model_validate(response.json()).results
        if not locations:
            raise CityError("Location not found")

        # Use the API's first match when a city name is ambiguous.
        location = locations[0]

        response = requests.get(
            FORECAST_URL,
            params={
                "latitude": location.latitude,
                "longitude": location.longitude,
                "current": "temperature_2m,relative_humidity_2m,wind_speed_10m",
                "temperature_unit": "celsius",
                "wind_speed_unit": "ms",
                "timezone": "GMT",
            },
            timeout=TIMEOUT_SECONDS,
        )
        response.raise_for_status()

        current = ForecastResponse.model_validate(response.json()).current
    except (requests.RequestException, ValidationError, ValueError) as exc:
        raise CityError(f"Could not retrieve valid weather data: {exc}") from exc

    return {
        "city": location.name,
        "region": location.admin1 or "",
        "country": location.country or "",
        "time": current.time,
        "temperature_c": current.temperature_2m,
        "wind_speed_ms": current.wind_speed_10m,
        "humidity_percent": current.relative_humidity_2m,
    }


async def fetch_cities(cities: list[str]) -> tuple[list[dict], list[tuple[str, str]]]:
    """Fetch cities concurrently, retaining input order and reporting individual failures."""
    semaphore = asyncio.Semaphore(MAX_CONCURRENT_CITIES)

    async def fetch(city):
        async with semaphore:
            try:
                return await asyncio.to_thread(fetch_city, city), None
            except CityError as exc:
                return None, (city, str(exc))

    results = await asyncio.gather(*(fetch(city) for city in cities))
    return [row for row, _ in results if row is not None], [
        error for _, error in results if error is not None
    ]
