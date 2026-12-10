"""Build data/de_load_hourly.csv from open data sources.

Sources
-------
* Load: ENTSO-E Transparency Platform actual total load for Germany, as
  republished by Open Power System Data (OPSD) time series, CC BY 4.0.
  https://data.open-power-system-data.org/time_series/
* Temperature: Open-Meteo historical archive (ERA5 reanalysis), CC BY 4.0.
  https://open-meteo.com/en/docs/historical-weather-api
  Population-weighted mean of the 6 largest German metro areas.
* Holidays: nationwide German public holidays from the `holidays` package.

Usage:  python data/fetch_data.py      (needs network + `pip install holidays`)
The output CSV is committed, so training itself needs no network access.
"""
import io
import pathlib

import holidays
import pandas as pd
import requests

OPSD_URL = "https://data.open-power-system-data.org/time_series/latest/time_series_60min_singleindex.csv"
LOAD_COL = "DE_load_actual_entsoe_transparency"
OUT = pathlib.Path(__file__).with_name("de_load_hourly.csv")

# (lat, lon, weight ~ metro population in millions)
CITIES = {
    "Berlin": (52.52, 13.41, 3.7),
    "Hamburg": (53.55, 10.00, 1.9),
    "Munich": (48.14, 11.58, 1.5),
    "Cologne": (50.94, 6.96, 1.1),
    "Frankfurt": (50.11, 8.68, 0.8),
    "Stuttgart": (48.78, 9.18, 0.6),
}


def fetch_load() -> pd.Series:
    raw = requests.get(OPSD_URL, timeout=600)
    raw.raise_for_status()
    df = pd.read_csv(io.BytesIO(raw.content), usecols=["utc_timestamp", LOAD_COL],
                     parse_dates=["utc_timestamp"], index_col="utc_timestamp")
    return df[LOAD_COL].dropna().rename("load_mw")


def fetch_temperature(start: str, end: str) -> pd.Series:
    total, wsum = None, 0.0
    for lat, lon, w in CITIES.values():
        r = requests.get("https://archive-api.open-meteo.com/v1/archive", timeout=120, params={
            "latitude": lat, "longitude": lon, "start_date": start, "end_date": end,
            "hourly": "temperature_2m", "timezone": "UTC"})
        r.raise_for_status()
        h = r.json()["hourly"]
        s = pd.Series(h["temperature_2m"], index=pd.to_datetime(h["time"], utc=True)) * w
        total = s if total is None else total + s
        wsum += w
    return (total / wsum).rename("temperature_celsius")


def main():
    load = fetch_load()
    start, end = load.index.min().strftime("%Y-%m-%d"), load.index.max().strftime("%Y-%m-%d")
    df = pd.concat([load, fetch_temperature(start, end)], axis=1).dropna()
    local = df.index.tz_convert("Europe/Berlin")
    de_holidays = holidays.Germany(years=sorted(set(local.year)))  # nationwide only
    df["hour_of_day"] = local.hour
    df["day_of_week"] = local.day_of_week
    df["is_holiday"] = [int(d in de_holidays) for d in local.date]
    df["temperature_celsius"] = df["temperature_celsius"].round(2)
    df.index.name = "utc_timestamp"
    df.to_csv(OUT)
    print(f"wrote {len(df)} rows {start}..{end} -> {OUT}")


if __name__ == "__main__":
    main()
