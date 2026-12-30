import pandas as pd
from pandas.testing import assert_frame_equal

from peakwatch.features import FEATURES, build, calendar, training_rows

ORIGIN = pd.Timestamp("2025-03-01")


def test_demand_after_the_origin_never_reaches_a_feature(demand, weather):
    changed = demand.copy()
    changed[ORIGIN:] = -1
    before = build(demand, weather, [ORIGIN])[FEATURES]
    after = build(changed, weather, [ORIGIN])[FEATURES]
    assert_frame_equal(before, after)


def test_observed_weather_after_the_origin_is_not_used_when_forecasts_are_given(demand, weather):
    forecasts = (weather + 1, weather + 2)
    changed = weather.copy()
    changed.loc[ORIGIN:] = 99
    before = build(demand, weather, [ORIGIN], forecasts)[FEATURES]
    after = build(demand, changed, [ORIGIN], forecasts)[FEATURES]
    assert_frame_equal(before, after)


def test_second_day_uses_the_two_day_ahead_forecast(demand, weather):
    table = build(demand, weather, [ORIGIN], (weather + 1, weather + 2))
    observed = weather["temperature_2m"].loc[table.index]
    assert (table["temp"] - observed).round(6).tolist() == [1] * 24 + [2] * 24


def test_changing_the_last_known_hour_does_reach_the_features(demand, weather):
    changed = demand.copy()
    changed[ORIGIN - pd.Timedelta(hours=1)] += 500
    before = build(demand, weather, [ORIGIN])
    after = build(changed, weather, [ORIGIN])
    assert (before["lag_day"] != after["lag_day"]).sum() == 2


def test_training_rows_stop_at_the_cutoff(demand, weather):
    table = build(demand, weather, pd.date_range("2025-02-01", "2025-03-20"))
    train = training_rows(table, ORIGIN)
    assert train.index.max() == ORIGIN - pd.Timedelta(hours=1)
    assert train["origin"].max() < ORIGIN


def test_temperature_mean_matches_a_direct_calculation(demand, weather):
    table = build(demand, weather, [ORIGIN])
    target = ORIGIN + pd.Timedelta(hours=30)
    expected = weather["temperature_2m"][target - pd.Timedelta(hours=23):target].mean()
    assert abs(table.loc[target, "temp_mean_24h"] - expected) < 1e-9


def test_calendar_uses_local_clock_and_ontario_holidays():
    times = pd.to_datetime(["2025-01-15 08:00", "2025-07-01 08:00", "2025-07-02 08:00"])
    days = calendar(times)
    assert days["hour"].tolist() == [8, 9, 9]
    assert days["holiday"].tolist() == [0, 1, 0]
    assert days["day_after_holiday"].tolist() == [0, 0, 1]
