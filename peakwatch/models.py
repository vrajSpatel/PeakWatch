"""The models being compared. All of them predict demand in MW from the same table."""
import warnings

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.compose import make_column_transformer
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder
from statsmodels.tsa.statespace.sarimax import SARIMAX

from .config import HORIZON, SEED
from .features import CATEGORICAL, FEATURES, calendar, degree_hours

QUANTILES = (0.1, 0.5, 0.9)
LGBM = dict(
    n_estimators=600, learning_rate=0.03, num_leaves=63, min_child_samples=100,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.7,
    random_state=SEED, deterministic=True, force_row_wise=True, n_jobs=4, verbose=-1,
)


def seasonal_naive(table):
    return table["lag_week"]


def fit_linear(train):
    encode = make_column_transformer(
        (OneHotEncoder(handle_unknown="ignore"), CATEGORICAL), remainder="passthrough"
    )
    return make_pipeline(encode, LinearRegression()).fit(train[FEATURES], train["demand"])


def fit_lightgbm(train, **settings):
    return lgb.LGBMRegressor(**{**LGBM, **settings}).fit(train[FEATURES], train["demand"])


def fit_quantiles(train):
    return {
        q: lgb.LGBMRegressor(objective="quantile", alpha=q, **LGBM)
        .fit(train[FEATURES], train["demand"])
        for q in QUANTILES
    }


def predict_quantiles(models, table):
    raw = np.column_stack([models[q].predict(table[FEATURES]) for q in QUANTILES])
    # the three models are fitted separately, so sort to stop the quantiles crossing
    return pd.DataFrame(np.sort(raw, axis=1), index=table.index, columns=["p10", "p50", "p90"])


def interval_margin(actual, quantiles, level=0.8):
    """Conformal adjustment: how many MW to widen the band so it covers `level` of recent hours."""
    miss = np.maximum(quantiles["p10"] - actual, actual - quantiles["p90"])
    return float(np.quantile(miss, level))


def sarimax_inputs(weather, times):
    days = calendar(times)
    heating, cooling = degree_hours(weather["temperature_2m"].to_numpy())
    day_off = (days["weekday"] >= 5) | (days["holiday"] == 1)
    return pd.DataFrame(
        {"heating": heating, "cooling": cooling, "day_off": day_off.to_numpy(float)}, index=times
    )


def sarimax_forecasts(demand, weather, forecasts, origins, history_days=28):
    """Fit once on the last 4 weeks, then roll forward a day at a time without refitting."""
    first = origins[0]
    past = pd.date_range(first - pd.Timedelta(days=history_days), first, freq="h", inclusive="left")
    scale = 1000  # GW keeps the optimiser stable
    inputs = demand[past] / scale, sarimax_inputs(weather.loc[past], past)
    orders = dict(order=(2, 0, 1), seasonal_order=(0, 1, 1, 24))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        # leaving the variance out of the search makes the fit several times faster
        fitted = SARIMAX(*inputs, **orders, concentrate_scale=True).fit(
            disp=False, maxiter=50, cov_type="none"
        )
    state = SARIMAX(*inputs, **orders).filter(np.append(fitted.params, fitted.scale))

    output = []
    for origin in origins:
        ahead = pd.date_range(origin, periods=HORIZON, freq="h")
        expected = pd.concat([forecasts[0].loc[ahead[:24]], forecasts[1].loc[ahead[24:]]])
        output.append(state.forecast(HORIZON, exog=sarimax_inputs(expected, ahead)).to_numpy())
        day = ahead[:24]
        state = state.extend(demand[day] / scale, sarimax_inputs(weather.loc[day], day))
    return np.concatenate(output) * scale
