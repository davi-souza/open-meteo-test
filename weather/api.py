"""HTTP interface for the existing weather processing pipeline."""

import json
from typing import Annotated, Literal

from fastapi import FastAPI
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    FiniteFloat,
    field_validator,
    model_validator,
)

from weather.cli import FIELDS
from weather.open_meteo import fetch_cities
from weather.processing import prepare

app = FastAPI(openapi_url=None)


class WeatherRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cities: Annotated[list[str], Field(min_length=1)]
    sort_by: Literal["temperature", "wind-speed", "humidity"] | None = None
    descending: bool = False
    min_temperature: FiniteFloat | None = None
    max_temperature: FiniteFloat | None = None
    min_wind_speed: FiniteFloat | None = None
    max_wind_speed: FiniteFloat | None = None
    min_humidity: FiniteFloat | None = None
    max_humidity: FiniteFloat | None = None

    @field_validator("cities")
    @classmethod
    def validate_cities(cls, cities: list[str]) -> list[str]:
        cities = [city.strip() for city in cities]
        if any(not city for city in cities):
            raise ValueError("City names cannot be empty")
        return cities

    @model_validator(mode="after")
    def validate_options(self):
        if self.descending and not self.sort_by:
            raise ValueError("descending requires sort_by")
        for name in FIELDS:
            name = name.replace("-", "_")
            minimum = getattr(self, f"min_{name}")
            maximum = getattr(self, f"max_{name}")
            if minimum is not None and maximum is not None and minimum > maximum:
                raise ValueError(f"min_{name} cannot exceed max_{name}")
        return self


@app.post("/weather")
async def weather(request: WeatherRequest):
    filters = {
        column: (
            getattr(request, f"min_{name.replace('-', '_')}"),
            getattr(request, f"max_{name.replace('-', '_')}"),
        )
        for name, column in FIELDS.items()
    }
    rows, errors = await fetch_cities(request.cities)
    result = prepare(rows, filters, FIELDS.get(request.sort_by), request.descending)
    return {
        "data": json.loads(result.to_json(orient="records", double_precision=15)),
        "errors": [{"city": city, "error": error} for city, error in errors],
    }
