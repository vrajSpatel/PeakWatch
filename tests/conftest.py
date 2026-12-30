import numpy as np
import pandas as pd
import pytest

from peakwatch.config import WEATHER


@pytest.fixture
def hours():
    return pd.date_range("2025-01-01", "2025-04-01", freq="h", inclusive="left")


@pytest.fixture
def demand(hours):
    rng = np.random.default_rng(0)
    daily = 2000 * np.sin(2 * np.pi * hours.hour / 24)
    return pd.Series(16000 + daily + rng.normal(0, 300, len(hours)), index=hours)


@pytest.fixture
def weather(hours):
    rng = np.random.default_rng(1)
    return pd.DataFrame(rng.normal(5, 10, (len(hours), 4)), index=hours, columns=WEATHER)
