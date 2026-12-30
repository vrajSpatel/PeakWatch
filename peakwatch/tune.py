"""Compare LightGBM settings on the validation year. The test year is never touched here.

Usage: python -m peakwatch.tune
"""
import pandas as pd
from joblib import Parallel, delayed

from . import data, models
from .backtest import point_scores
from .config import RESULTS, VALIDATION
from .features import FEATURES, build, training_rows

SETTINGS = {
    "small trees": dict(num_leaves=15, n_estimators=600),
    "medium trees": dict(num_leaves=63, n_estimators=600),
    "medium trees, longer": dict(num_leaves=63, n_estimators=1500),
    "large trees": dict(num_leaves=127, n_estimators=600),
}


def predict(table, test, start, end, settings):
    model = models.fit_lightgbm(training_rows(table, start), **settings)
    chosen = test[(test["origin"] >= start) & (test["origin"] < end)]
    return chosen[["demand"]].assign(prediction=model.predict(chosen[FEATURES]))


def main():
    demand, weather, forecasts = data.load_demand(), data.load_weather(), data.load_past_forecasts()
    start, end = VALIDATION
    first = demand.index[0] + pd.Timedelta(days=7)
    table = build(demand, weather, pd.date_range(first, end, inclusive="left"))
    test = build(demand, weather, pd.date_range(start, end, inclusive="left"), forecasts)
    quarters = pd.date_range(start, end, freq="3MS")
    folds = [
        (name, delayed(predict)(table, test, a, b, settings))
        for name, settings in SETTINGS.items() for a, b in zip(quarters[:-1], quarters[1:])
    ]
    output = Parallel(n_jobs=4)(job for _, job in folds)

    rows = {}
    for name in SETTINGS:
        result = pd.concat([o for (label, _), o in zip(folds, output) if label == name])
        rows[name] = point_scores(result["demand"], result["prediction"])
    scores = pd.DataFrame(rows).T.round(2)
    scores.to_csv(RESULTS / "tuning.csv", index_label="settings")
    print(scores)


if __name__ == "__main__":
    main()
