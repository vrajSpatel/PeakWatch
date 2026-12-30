import numpy as np
import pandas as pd

from peakwatch.backtest import interval_scores, pinball_loss, point_scores
from peakwatch.features import build
from peakwatch.models import interval_margin, seasonal_naive


def test_seasonal_naive_is_the_same_hour_last_week(demand, weather):
    table = build(demand, weather, [pd.Timestamp("2025-03-15")])
    prediction = seasonal_naive(table)
    assert prediction["2025-03-15 17:00"] == demand["2025-03-08 17:00"]
    assert prediction["2025-03-16 09:00"] == demand["2025-03-09 09:00"]


def test_point_scores_by_hand():
    index = pd.date_range("2025-01-01", periods=2, freq="h")
    scores = point_scores(pd.Series([100.0, 200.0], index), pd.Series([110.0, 190.0], index))
    assert np.isclose(scores["MAPE"], 7.5)
    assert scores["MAE"] == 10
    assert scores["peak_hour_MAE"] == 10


def test_pinball_loss_charges_more_for_the_unlikely_side():
    actual = np.array([100.0])
    assert np.isclose(pinball_loss(actual, np.array([110.0]), 0.9), 1.0)
    assert np.isclose(pinball_loss(actual, np.array([90.0]), 0.9), 9.0)


def test_interval_margin_reaches_the_requested_coverage():
    actual = pd.Series(np.arange(100.0))
    band = pd.DataFrame({"p10": np.full(100, 40.0), "p50": 50.0, "p90": np.full(100, 60.0)})
    margin = interval_margin(actual, band)
    band["p10"] -= margin
    band["p90"] += margin
    assert interval_scores(actual, band)["coverage"] >= 80
