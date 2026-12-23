---
title: "Open-Meteo weather contract"
description: "How city matches, forecast timestamps, unit conversions, and partial failures affect weather CSV results."
---

Use the first geocoding match for each input. Current conditions and their validated timestamp come from the forecast API; request timestamps in UTC, temperature in Celsius, and wind speed in meters per second. Calculate Fahrenheit and miles per hour after loading the records into a DataFrame. The CSV contains the resolved city and the requested weather measurements, but excludes region, country, and timestamp.

A failed city does not prevent successful cities from being written. Report each failure and return a nonzero exit status, including when every city fails. Always replace weather_data.csv, including with headers only when no rows remain.
