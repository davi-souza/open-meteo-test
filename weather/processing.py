"""Convert, filter, and sort weather records using pandas."""

import pandas as pd

COLUMNS = {
    "city": "City",
    "temperature_c": "Temperature (C)",
    "temperature_f": "Temperature (F)",
    "humidity_percent": "Humidity (%)",
    "wind_speed_ms": "Wind Speed (m/s)",
    "wind_speed_mph": "Wind Speed (mph)",
}


def prepare(
    rows: list[dict], filters: dict, sort_by: str | None, descending: bool
) -> pd.DataFrame:
    frame = pd.DataFrame(
        rows,
        columns=[
            column
            for column in COLUMNS
            if column not in {"temperature_f", "wind_speed_mph"}
        ],
    )
    # Convert before formatting so filtering and sorting retain full precision.
    frame["temperature_f"] = frame["temperature_c"] * 9 / 5 + 32
    frame["wind_speed_mph"] = frame["wind_speed_ms"] * 2.2369362920544
    for column, (minimum, maximum) in filters.items():
        if minimum is not None:
            frame = frame[frame[column] >= minimum]
        if maximum is not None:
            frame = frame[frame[column] <= maximum]
    if sort_by:
        frame = frame.sort_values(sort_by, ascending=not descending, kind="stable")
    return frame[list(COLUMNS)].rename(columns=COLUMNS)
