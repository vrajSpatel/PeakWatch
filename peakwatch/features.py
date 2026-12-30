"""Build the model table: one row per forecast origin and target hour.

A forecast origin is midnight EST at the start of a day. Demand before the origin
is known, and the 48 hours after it are the targets. Everything taken from the
demand series is indexed relative to the origin, so later demand cannot get in.
"""
import holidays
import numpy as np
import pandas as pd

from .config import HORIZON

HISTORY = 168
CATEGORICAL = ["hour", "weekday", "month"]
FEATURES = CATEGORICAL + [
    "horizon", "day_of_year", "holiday", "day_after_holiday",
    "temp", "humidity", "wind", "cloud", "heating", "cooling",
    "temp_mean_24h", "temp_mean_72h", "temp_change",
    "lag_day", "lag_week", "same_hour_mean_7d", "mean_24h", "mean_168h",
]


def ontario_holidays(years):
    days = holidays.country_holidays("CA", subdiv="ON", years=years)
    return pd.DatetimeIndex(sorted(days))


def calendar(times):
    """Calendar features. Hour is local clock time, because people follow the clock, not EST."""
    local = times.tz_localize("Etc/GMT+5").tz_convert("America/Toronto").tz_localize(None)
    days = local.normalize()
    off = ontario_holidays(range(times.min().year - 1, times.max().year + 2))
    return pd.DataFrame({
        "hour": local.hour,
        "weekday": local.day_of_week,
        "month": local.month,
        "day_of_year": local.day_of_year,
        "holiday": days.isin(off).astype(int),
        "day_after_holiday": (days - pd.Timedelta(days=1)).isin(off).astype(int),
    }, index=times)


def degree_hours(temp):
    """How far the temperature is below 16 C (heating) or above 18 C (cooling)."""
    return np.clip(16 - temp, 0, None), np.clip(temp - 18, 0, None)


def build(demand, weather, origins, forecasts=None):
    """Features for each origin.

    `weather` is observed weather. If `forecasts` (one day ahead, two days ahead) is
    given, the target hours use those instead, which is what a live forecast would see.
    """
    origins = pd.DatetimeIndex(origins)
    past_steps = np.arange(-HISTORY, 0)
    ahead_steps = np.arange(HORIZON)
    n = len(origins)

    def window(table, steps):
        times = (origins.to_numpy()[:, None] + steps * np.timedelta64(1, "h")).ravel()
        return table.reindex(times).to_numpy().reshape(n, len(steps), *table.shape[1:])

    past = window(demand, past_steps)
    if forecasts is None:
        ahead = window(weather, ahead_steps)
    else:
        first, second = forecasts
        ahead = np.concatenate(
            [window(first, ahead_steps[:24]), window(second, ahead_steps[24:])], axis=1
        )

    temp = np.concatenate([window(weather, past_steps)[:, :, 0], ahead[:, :, 0]], axis=1)
    running = np.cumsum(temp, axis=1)
    now = HISTORY + ahead_steps
    hour = ahead_steps % 24
    lag_day = HISTORY - 24 + hour

    heating, cooling = degree_hours(ahead[:, :, 0])
    columns = {
        "horizon": np.tile(ahead_steps, (n, 1)),
        "temp": ahead[:, :, 0],
        "humidity": ahead[:, :, 1],
        "wind": ahead[:, :, 2],
        "cloud": ahead[:, :, 3],
        "heating": heating,
        "cooling": cooling,
        "temp_mean_24h": (running[:, now] - running[:, now - 24]) / 24,
        "temp_mean_72h": (running[:, now] - running[:, now - 72]) / 72,
        "temp_change": ahead[:, :, 0] - temp[:, lag_day],
        "lag_day": past[:, lag_day],
        "lag_week": past[:, ahead_steps],
        "same_hour_mean_7d": past.reshape(n, 7, 24).mean(axis=1)[:, hour],
        "mean_24h": np.repeat(past[:, -24:].mean(axis=1), HORIZON).reshape(n, HORIZON),
        "mean_168h": np.repeat(past.mean(axis=1), HORIZON).reshape(n, HORIZON),
    }
    times = pd.DatetimeIndex(
        (origins.to_numpy()[:, None] + ahead_steps * np.timedelta64(1, "h")).ravel()
    )
    table = pd.DataFrame({name: values.ravel() for name, values in columns.items()}, index=times)
    table = pd.concat([table, calendar(times)], axis=1)
    table["origin"] = np.repeat(origins, HORIZON)
    table["demand"] = demand.reindex(times).to_numpy()
    return table


def training_rows(table, cutoff):
    """Rows whose target hour was already known at the cutoff."""
    known = table[(table.index < cutoff) & (table["origin"] < cutoff)]
    return known.dropna(subset=["demand"])
