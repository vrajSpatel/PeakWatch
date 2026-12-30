import pandas as pd

from peakwatch.peaks import alert_level, monthly_peak_days


def flat_demand():
    index = pd.date_range("2025-01-01", "2025-03-01", freq="h", inclusive="left")
    return pd.Series(15000.0, index=index)


def test_alert_level_ignores_demand_after_the_origin():
    demand = flat_demand()
    origin = pd.Timestamp("2025-02-10")
    demand["2025-02-05 17:00":"2025-02-05 21:00"] = [20000, 21000, 22000, 21500, 20500]
    demand[origin:] = 30000
    assert alert_level(demand, origin) == 20000


def test_monthly_peak_days_finds_the_days_holding_the_top_five_hours():
    demand = flat_demand()
    demand["2025-01-20 17:00":"2025-01-20 19:00"] = 21000
    demand["2025-01-22 17:00":"2025-01-22 18:00"] = 20000
    days = monthly_peak_days(demand[:"2025-01-31"])
    assert days.tolist() == [pd.Timestamp("2025-01-20"), pd.Timestamp("2025-01-22")]
