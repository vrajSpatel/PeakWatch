"""Rolling-origin backtest.

Each fold is one month. The models are trained on everything before the month starts,
then make a 48-hour forecast at midnight on every day of that month.
"""
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from threadpoolctl import threadpool_limits

from . import models
from .features import build, training_rows

CALIBRATION_DAYS = 60
POINT_MODELS = {
    "naive": "Seasonal naive",
    "linear": "Linear regression",
    "sarimax": "SARIMAX",
    "lightgbm": "LightGBM",
    "p50": "LightGBM median",
}


def pinball_loss(actual, predicted, quantile):
    miss = actual - predicted
    return np.maximum(quantile * miss, (quantile - 1) * miss).mean()


def point_scores(actual, predicted):
    error = (predicted - actual).abs()
    peak_hours = actual.groupby(actual.index.normalize()).idxmax()
    return {
        "MAPE": 100 * (error / actual).mean(),
        "MAE": error.mean(),
        "peak_hour_MAE": error[error.index.isin(peak_hours)].mean(),
    }


def interval_scores(actual, band):
    inside = (actual >= band["p10"]) & (actual <= band["p90"])
    return {
        "coverage": 100 * inside.mean(),
        "width": (band["p90"] - band["p10"]).mean(),
        "pinball": np.mean([pinball_loss(actual, band[f"p{q}"], q / 100) for q in (10, 50, 90)]),
    }


def fit_interval_model(table, cutoff, calibration):
    """Quantile models, plus the margin that corrects their band.

    The margin comes from the 60 days before the cutoff, using models that did not
    train on those days. The final models are then refitted on everything.
    """
    start = cutoff - pd.Timedelta(days=CALIBRATION_DAYS)
    early = models.fit_quantiles(training_rows(table, start))
    recent = training_rows(calibration[calibration["origin"] >= start], cutoff)
    margin = models.interval_margin(recent["demand"], models.predict_quantiles(early, recent))
    return models.fit_quantiles(training_rows(table, cutoff)), margin


def run_fold(start, end, demand, weather, forecasts):
    origins = pd.date_range(start, end, inclusive="left")
    first = demand.index[0] + pd.Timedelta(days=7)
    table = build(demand, weather, pd.date_range(first, start, inclusive="left"))
    test = build(demand, weather, origins, forecasts)
    recent_days = pd.date_range(start - pd.Timedelta(days=CALIBRATION_DAYS), start, inclusive="left")
    calibration = build(demand, weather, recent_days, forecasts)
    train = training_rows(table, start)

    output = test[["origin", "horizon", "demand", "temp", "holiday"]].copy()
    output["naive"] = models.seasonal_naive(test)
    output["linear"] = models.fit_linear(train).predict(test[models.FEATURES])
    point = models.fit_lightgbm(train)
    output["lightgbm"] = point.predict(test[models.FEATURES])
    perfect = build(demand, weather, origins)
    output["lightgbm_perfect_weather"] = point.predict(perfect[models.FEATURES])

    quantiles, margin = fit_interval_model(table, start, calibration)
    band = models.predict_quantiles(quantiles, test)
    output["raw_p10"], output["raw_p90"] = band["p10"], band["p90"]
    output["p10"], output["p50"] = band["p10"] - margin, band["p50"]
    output["p90"] = band["p90"] + margin
    return output


def run_sarimax(start, end, demand, weather, forecasts):
    # its matrices are small, so extra BLAS threads only slow it down
    with threadpool_limits(1):
        origins = pd.date_range(start, end, inclusive="left")
        return models.sarimax_forecasts(demand, weather, forecasts, origins)


def run(period, demand, weather, forecasts):
    starts = pd.date_range(period[0], period[1], freq="MS")
    months = list(zip(starts[:-1], starts[1:]))
    inputs = demand, weather, forecasts
    folds = Parallel(n_jobs=4)(delayed(run_fold)(*month, *inputs) for month in months)
    sarimax = Parallel(n_jobs=4)(delayed(run_sarimax)(*month, *inputs) for month in months)
    output = pd.concat(folds, keys=range(1, len(folds) + 1), names=["fold", "time"])
    output["sarimax"] = np.concatenate(sarimax)
    return output.reset_index("fold")


def score_table(predictions):
    rows = {
        label: point_scores(predictions["demand"], predictions[name])
        for name, label in POINT_MODELS.items() if name in predictions
    }
    return pd.DataFrame(rows).T
