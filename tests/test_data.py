import pandas as pd
import pytest

from peakwatch.data import clean_demand


def report(start, end):
    days = pd.date_range(start, end)
    return pd.DataFrame({
        "Date": [f"{d:%Y-%m-%d}" for d in days for _ in range(24)],
        "Hour": list(range(1, 25)) * len(days),
        "Ontario Demand": 15000 + pd.RangeIndex(24 * len(days)),
    })


@pytest.mark.parametrize("clock_change", ["2025-03-09", "2025-11-02"])
def test_clock_change_days_have_24_rows(clock_change):
    day = pd.Timestamp(clock_change)
    demand = clean_demand(report(day - pd.Timedelta(days=1), day + pd.Timedelta(days=1)))
    assert demand.groupby(demand.index.normalize()).size().tolist() == [24, 24, 24]


def test_hour_one_starts_at_midnight():
    demand = clean_demand(report("2025-01-01", "2025-01-01"))
    assert demand.index[0] == pd.Timestamp("2025-01-01 00:00")


def test_missing_hour_and_impossible_value_are_filled():
    raw = report("2025-05-01", "2025-05-01")
    raw.loc[5, "Ontario Demand"] = 0
    demand = clean_demand(raw.drop(index=2))
    assert len(demand) == 24
    assert demand.iloc[2] == 15002
    assert demand.iloc[5] == 15005


def test_long_gap_is_an_error():
    raw = report("2025-05-01", "2025-05-01").drop(index=range(5, 10))
    with pytest.raises(ValueError, match="gap longer than 3 hours"):
        clean_demand(raw)
