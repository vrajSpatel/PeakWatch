"""Peak alerts, always judged on the forecast for tomorrow (24 to 47 hours ahead)."""
import pandas as pd

TOP_HOURS = 5
LOOKBACK = pd.Timedelta(days=30)


def alert_level(demand, origin):
    """The fifth-highest hour of the last 30 days, using only demand before the origin."""
    recent = demand[origin - LOOKBACK : origin - pd.Timedelta(hours=1)]
    return recent.nlargest(TOP_HOURS).iloc[-1]


def monthly_peak_days(demand):
    """Days that contain at least one of the five highest hours of their month."""
    top = demand.groupby(demand.index.to_period("M"), group_keys=False).nlargest(TOP_HOURS)
    return pd.DatetimeIndex(top.index.normalize().unique())


def daily_peaks(predictions, demand):
    """One row per day: when the peak was forecast, when it came, and whether we warned.

    The alert compares the top of the band (p90) with the alert level. Using the median
    caught far fewer peaks in the validation year, and a missed peak costs more than a
    false alarm.
    """
    tomorrow = predictions[predictions["horizon"] >= 24]
    peak_days = monthly_peak_days(demand)
    rows = []
    for origin, day in tomorrow.groupby("origin"):
        actual, forecast = day["demand"].idxmax(), day["p50"].idxmax()
        date = day.index[0]
        rows.append({
            "date": date,
            "actual_hour": actual.hour,
            "forecast_hour": forecast.hour,
            "actual_mw": day["demand"].max(),
            "forecast_mw": day["p50"].max(),
            "alert": day["p90"].max() >= alert_level(demand, origin),
            "peak_day": date in peak_days,
        })
    return pd.DataFrame(rows).set_index("date")


def summarise(peaks):
    gap = (peaks["actual_hour"] - peaks["forecast_hour"]).abs()
    caught = peaks["alert"] & peaks["peak_day"]
    return {
        "days": len(peaks),
        "peak_hour_exact": int((gap == 0).sum()),
        "peak_hour_within_1h": int((gap <= 1).sum()),
        "peak_size_MAPE": 100 * ((peaks["forecast_mw"] / peaks["actual_mw"]) - 1).abs().mean(),
        "monthly_peak_days": int(peaks["peak_day"].sum()),
        "monthly_peak_days_caught": int(caught.sum()),
        "alerts_sent": int(peaks["alert"].sum()),
    }
