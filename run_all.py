"""Rebuild everything: data, backtest, error analysis, charts and today's forecast."""
import json

import pandas as pd

from peakwatch import charts, daily, data
from peakwatch.backtest import CALIBRATION_DAYS, interval_scores, run, score_table
from peakwatch.config import RESULTS, TEST, VALIDATION
from peakwatch.peaks import daily_peaks, summarise


def error_analysis(predictions):
    """Mean absolute percentage error of the published forecast by type of day, hour, and worst days."""
    table = predictions.copy()
    table["day"] = table.index.normalize()
    table["error"] = 100 * (table["p50"] / table["demand"] - 1).abs()
    table["naive_error"] = 100 * (table["naive"] / table["demand"] - 1).abs()
    temp = table.groupby("day")["temp"]
    hot = temp.transform("max") >= 28
    cold = temp.transform("mean") <= -8
    holiday = table.groupby("day")["holiday"].transform("max") == 1
    clocks = pd.date_range(TEST[0], TEST[1], freq="h", tz="America/Toronto")
    offset = pd.Series([t.utcoffset() for t in clocks], index=clocks.tz_localize(None).normalize())
    change_days = offset.groupby(level=0).nunique().loc[lambda n: n > 1].index
    clock_change = table["day"].isin(change_days)
    groups = {
        "Ordinary days": ~(hot | cold | holiday | clock_change),
        "Hot days (28 °C or more)": hot,
        "Cold days (-8 °C or less)": cold,
        "Holidays": holiday,
        "Clock change days": clock_change,
    }
    by_condition = pd.DataFrame({
        name: {
            "days": table.loc[rows, "day"].nunique(),
            "MAPE": table.loc[rows, "error"].mean(),
            "naive_MAPE": table.loc[rows, "naive_error"].mean(),
        }
        for name, rows in groups.items()
    }).T
    by_hour = table.groupby(table.index.hour)[["error", "naive_error"]].mean()
    by_hour.columns = ["LightGBM median", "Seasonal naive"]
    worst = table.groupby("day").agg(
        MAPE=("error", "mean"), temp=("temp", "mean"), holiday=("holiday", "max"),
        bias_mw=("p50", "mean"), demand=("demand", "mean"),
    )
    worst["bias_mw"] -= worst.pop("demand")
    return by_condition, by_hour, worst.nlargest(10, "MAPE")


def main():
    today = pd.Timestamp.now(tz="Etc/GMT+5").tz_localize(None).normalize()
    data.download(today)
    data.download_past_forecasts(VALIDATION[0] - pd.Timedelta(days=CALIBRATION_DAYS), today)
    demand, weather, past_forecasts = data.load_demand(), data.load_weather(), data.load_past_forecasts()
    RESULTS.mkdir(exist_ok=True)

    print("Backtest: 12 monthly folds, a 48-hour forecast every day")
    predictions = run(TEST, demand, weather, past_forecasts)
    scores = score_table(predictions)
    scores.round(2).to_csv(RESULTS / "scores.csv", index_label="model")
    print(scores.round(2))

    raw = predictions[["raw_p10", "p50", "raw_p90"]].set_axis(["p10", "p50", "p90"], axis=1)
    peaks = daily_peaks(predictions, demand)
    complete = peaks[peaks.index < TEST[1]]
    perfect = score_table(predictions.assign(lightgbm=predictions["lightgbm_perfect_weather"]))
    summary = {
        "years_of_demand": round(len(demand) / 8766, 1),
        "folds": int(predictions["fold"].nunique()),
        "forecasts": int(predictions["origin"].nunique()),
        "interval": interval_scores(predictions["demand"], predictions),
        "interval_before_adjustment": interval_scores(predictions["demand"], raw),
        "LightGBM_MAPE_with_perfect_weather": perfect.loc["LightGBM", "MAPE"],
        "peaks": summarise(complete),
    }
    summary = json.loads(json.dumps(summary), parse_float=lambda x: round(float(x), 2))
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    complete.round(1).to_csv(RESULTS / "daily_peaks.csv")

    by_condition, by_hour, worst = error_analysis(predictions)
    by_condition.round(2).to_csv(RESULTS / "errors_by_condition.csv", index_label="days_type")
    by_hour.round(2).to_csv(RESULTS / "errors_by_hour.csv", index_label="hour")
    worst.round(1).to_csv(RESULTS / "worst_days.csv")

    charts.exploration(demand, weather)
    charts.forecast_example(predictions, complete["actual_mw"].idxmax() - pd.Timedelta(days=3))
    charts.errors(by_condition, by_hour)

    daily.main()


if __name__ == "__main__":
    main()
