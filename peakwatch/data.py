"""Download the raw files and turn them into clean hourly tables.

Every timestamp is the start of the hour in Eastern Standard Time, all year,
because that is the clock IESO uses for its demand reports.
"""
import json
import time

import numpy as np
import pandas as pd
import requests

from .config import CITIES, FIRST_YEAR, RAW, WEATHER

DEMAND_URL = "https://reports-public.ieso.ca/public/Demand/PUB_Demand_{year}.csv"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
PAST_FORECAST_URL = "https://previous-runs-api.open-meteo.com/v1/forecast"


def fetch(url, params=None, attempts=6):
    for attempt in range(attempts):
        try:
            response = requests.get(url, params=params, timeout=120)
            if response.status_code == 200:
                return response.content
            problem = f"HTTP {response.status_code}"
        except requests.RequestException as error:
            problem = type(error).__name__
        print(f"  {problem} from {url}, retrying")
        time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"Could not download {url}")


def weather_params(variables, **extra):
    return {
        "latitude": ",".join(str(c[0]) for c in CITIES.values()),
        "longitude": ",".join(str(c[1]) for c in CITIES.values()),
        "hourly": ",".join(variables),
        "timezone": "GMT",
        **extra,
    }


def past_forecast_variables():
    return [f"{name}_previous_day{day}" for day in (1, 2) for name in WEATHER]


def download(today):
    """Fetch what is missing. Finished periods are kept, the current one is refreshed."""
    RAW.mkdir(parents=True, exist_ok=True)
    yesterday = today - pd.Timedelta(days=1)

    for year in range(FIRST_YEAR, today.year + 1):
        path = RAW / f"demand_{year}.csv"
        if year == today.year or not path.exists():
            path.write_bytes(fetch(DEMAND_URL.format(year=year)))

        # 1 January has no finished day in the new year yet
        end = min(pd.Timestamp(year, 12, 31), yesterday)
        path = RAW / f"weather_{year}.json"
        if end.year == year and (year == today.year or not path.exists()):
            params = weather_params(WEATHER, start_date=f"{year}-01-01", end_date=f"{end:%Y-%m-%d}")
            path.write_bytes(fetch(ARCHIVE_URL, params))

    params = weather_params(WEATHER, past_days=7, forecast_days=4)
    (RAW / "weather_latest.json").write_bytes(fetch(FORECAST_URL, params))


def download_past_forecasts(start, today):
    """Weather forecasts as they were issued one and two days ahead, month by month."""
    for month in pd.date_range(start.replace(day=1), today, freq="MS"):
        path = RAW / f"past_forecast_{month:%Y-%m}.json"
        # one day extra because the API works in GMT and we work in EST
        last = month + pd.offsets.MonthEnd(0) + pd.Timedelta(days=1)
        if path.exists() and last < today:
            continue
        params = weather_params(
            past_forecast_variables(),
            start_date=f"{month:%Y-%m-%d}", end_date=f"{min(last, today):%Y-%m-%d}",
        )
        path.write_bytes(fetch(PAST_FORECAST_URL, params))


def clean_demand(raw):
    """Return demand with exactly 24 rows per day. Rules are in docs/data-notes.md."""
    index = pd.to_datetime(raw["Date"]) + pd.to_timedelta(raw["Hour"] - 1, unit="h")
    demand = pd.Series(raw["Ontario Demand"].to_numpy(float), index=index, name="demand")
    demand = demand[~demand.index.duplicated(keep="last")].sort_index()
    demand = demand.where(demand.between(8_000, 30_000))
    demand = demand.asfreq("h").interpolate(limit=3, limit_area="inside")
    if demand.isna().any():
        raise ValueError(f"Demand gap longer than 3 hours near {demand.index[demand.isna()][0]}")
    return demand


def load_demand():
    files = sorted(RAW.glob("demand_*.csv"))
    return clean_demand(pd.concat([pd.read_csv(f, skiprows=3) for f in files]))


def read_weather(path):
    """Population-weighted average of the three cities."""
    weights = np.array([c[2] for c in CITIES.values()])
    tables = []
    for city in json.loads(path.read_text()):
        table = pd.DataFrame(city["hourly"]).set_index("time").astype(float)
        table.index = pd.to_datetime(table.index) - pd.Timedelta(hours=5)  # GMT to EST
        tables.append(table)
    return sum(t * w for t, w in zip(tables, weights / weights.sum()))


def load_weather():
    """Observed weather, topped up with the current forecast for the last and next few days."""
    observed = pd.concat([read_weather(f) for f in sorted(RAW.glob("weather_2*.json"))])
    observed = observed[~observed.index.duplicated()].dropna()
    return observed.combine_first(read_weather(RAW / "weather_latest.json")).asfreq("h")


def load_past_forecasts():
    """Two tables: weather as forecast one day ahead and two days ahead."""
    table = pd.concat([read_weather(f) for f in sorted(RAW.glob("past_forecast_*.json"))])
    table = table[~table.index.duplicated()].sort_index()
    table = table.asfreq("h").interpolate(limit=6)
    return [
        table[[f"{name}_previous_day{day}" for name in WEATHER]].set_axis(WEATHER, axis=1)
        for day in (1, 2)
    ]
