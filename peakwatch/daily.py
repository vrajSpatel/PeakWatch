"""Daily job: refresh the data, retrain, and write the forecast for today and tomorrow.

Usage: python -m peakwatch.daily
"""
import json

import pandas as pd

from . import data
from .backtest import CALIBRATION_DAYS, fit_interval_model, run_fold
from .config import HORIZON, RESULTS
from .features import build
from .models import predict_quantiles
from .peaks import alert_level


def make_forecast(demand, weather, past_forecasts, origin):
    first = demand.index[0] + pd.Timedelta(days=7)
    table = build(demand, weather, pd.date_range(first, origin, inclusive="left"))
    recent = pd.date_range(origin - pd.Timedelta(days=CALIBRATION_DAYS), origin, inclusive="left")
    calibration = build(demand, weather, recent, past_forecasts)
    quantiles, margin = fit_interval_model(table, origin, calibration)

    ahead = build(demand, weather, [origin])
    band = predict_quantiles(quantiles, ahead)
    band["p10"] -= margin
    band["p90"] += margin
    band["temp"] = ahead["temp"]
    return band.rename_axis("time")


def main():
    now = pd.Timestamp.now(tz="Etc/GMT+5").tz_localize(None)
    today = now.normalize()
    data.download(today)
    data.download_past_forecasts(today - pd.Timedelta(days=CALIBRATION_DAYS + 8), today)
    demand, weather = data.load_demand(), data.load_weather()
    past_forecasts = data.load_past_forecasts()

    origin = (demand.index[-1] + pd.Timedelta(hours=1)).normalize()
    forecast = make_forecast(demand, weather, past_forecasts, origin)

    # What this method would have said about each day of last week, one day ahead
    week = run_fold(
        origin - pd.Timedelta(days=8), origin - pd.Timedelta(days=1),
        demand, weather, past_forecasts,
    )
    week = week.loc[week["horizon"] >= 24, ["demand", "p10", "p50", "p90"]].rename_axis("time")

    level = alert_level(demand, origin)
    days = forecast.groupby(forecast.index.normalize())
    status = {
        "issued": f"{now:%Y-%m-%d %H:%M}",
        "demand_until": f"{origin:%Y-%m-%d}",
        "alert_level_mw": round(level),
        "days": [
            {
                "date": f"{date:%Y-%m-%d}",
                "peak_hour": int(day["p50"].idxmax().hour),
                "peak_mw": round(day["p50"].max()),
                "alert": bool(day["p90"].max() >= level),
            }
            for date, day in days
        ],
    }

    RESULTS.mkdir(exist_ok=True)
    forecast.round(1).to_csv(RESULTS / "forecast.csv")
    week.round(1).to_csv(RESULTS / "last_week.csv")
    (RESULTS / "forecast_status.json").write_text(json.dumps(status, indent=2) + "\n")

    print(f"{HORIZON}-hour forecast from {origin:%Y-%m-%d} (EST), alert level {level:,.0f} MW")
    for day in status["days"]:
        warning = "PEAK ALERT" if day["alert"] else "no alert"
        print(f"  {day['date']}: {day['peak_mw']:,} MW at {day['peak_hour']:02d}:00, {warning}")


if __name__ == "__main__":
    main()
