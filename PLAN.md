# Plan

1. Download and clean IESO demand and Open-Meteo weather
2. Explore the daily, weekly and yearly patterns, temperature and holidays
3. Build features, with a test that nothing leaks from the future
4. Models: seasonal naive, linear regression, SARIMAX, LightGBM, LightGBM quantiles
5. Backtest: 12 monthly folds with a 48-hour forecast every day
6. Error analysis: holidays, heat, cold, clock changes
7. Peak alert, scored a day ahead
8. Daily job that writes the next forecast
9. Streamlit dashboard

## Layout

```
run_all.py            rebuilds everything
app.py                dashboard
peakwatch/
  config.py           dates, cities, paths
  data.py             download and clean
  features.py         model table
  models.py           the five models
  backtest.py         folds and scores
  peaks.py            peak alerts
  charts.py           charts for the docs
  tune.py             LightGBM settings, on the validation year
  daily.py            daily forecast job
tests/
docs/                 data notes, exploration, error analysis
results/              tables the dashboard reads
data/raw/             untouched downloads (not in git)
```
