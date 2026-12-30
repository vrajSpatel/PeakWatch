# PeakWatch

PeakWatch forecasts Ontario's electricity demand for every hour of the next two days, shows how sure it is, and warns when a demand peak is likely.

**Result:** over a full year of daily 48-hour forecasts, the average miss was **3.26%**, half that of the usual simple method (6.58%).

![Forecast made the day before against actual demand, in the week of the 2026 record](docs/charts/forecast_week.png)

## In plain words

Electricity is hard to store at scale, so the grid has to produce what people use, hour by hour. If the operator expects too little, it has to find expensive power at the last minute. If it expects too much, plants run for nothing.

Demand follows habits and weather. People get home at 5 pm, offices close on weekends, and air conditioners start when it gets hot. PeakWatch learns those habits from six years of public data, looks at the weather forecast, and estimates what the next two days will look like.

It gives a range as well as a single number: "about 18,200 MW at 5 pm, most likely between 17,200 and 18,800". That helps whoever has to plan, because they can see how wrong the number could be.

Peaks get special attention. Large businesses in Ontario can lower their bills by using less power in the province's few highest hours of the year, so a warning the day before is worth money.

## Results

Each model made the same 365 forecasts, one per day from December 2025 to November 2026. It only saw data from before the month it was forecasting, and it got the weather forecast that existed at the time, not the weather that actually happened.

| Model | Average miss (MAPE) | Miss at the daily peak |
|---|---|---|
| Same hour last week (baseline) | 6.58% | 1,194 MW |
| SARIMAX | 4.47% | 841 MW |
| Linear regression | 4.15% | 772 MW |
| LightGBM | 3.34% | 712 MW |
| **LightGBM median** | **3.26%** | **709 MW** |

- **Range:** the 80% band held the real value 79.2% of the time. Before calibration it was only 50.9%.
- **Daily peak:** the hour was right, give or take one, on 304 of 364 days.
- **Biggest peaks:** 12 of the 25 days with a top-five hour of their month got a warning the day before. 38 other warnings were false alarms.

**Weak spots:** summer heat (5.2% on days of 28 °C or more), and a tendency to run about 2% low as demand grows. See the [error analysis](docs/error-analysis.md).

## How it works

```mermaid
flowchart LR
    A[IESO hourly demand] --> C[Clean]
    B[Open-Meteo weather] --> C
    H[Ontario holidays] --> D
    C --> D[Features]
    D --> E[Backtest of 5 models]
    D --> F[Daily forecast with band]
    E --> G[Dashboard]
    F --> G
    F --> P[Peak alert]
```

- **Features:** local hour, weekday, month, holidays, temperature averaged over Toronto, Ottawa and London, heating and cooling degrees, and demand from the last day and week.
- **No peeking:** a test changes all demand after the forecast time and checks that no feature moves.
- **Band:** three LightGBM models predict the 10th, 50th and 90th percentile. The band is then widened by how far it missed on the last 60 days.

| Folder | Contents |
|---|---|
| `peakwatch/` | The pipeline: data, features, models, backtest, daily job |
| `app.py` | Streamlit dashboard |
| `docs/` | [Data notes](docs/data-notes.md), [exploration](docs/exploration.md), [error analysis](docs/error-analysis.md) |
| `results/` | Tables the dashboard reads |
| `tests/` | pytest suite |

## Run it

On Windows, double-click `run.bat`. It needs Python 3.11 or newer and opens the dashboard with a fresh forecast.

To rebuild everything, including the backtest:

```
python run_all.py
```

That takes about 5 minutes, plus 10 to 15 for the first download. All data is free and needs no account. More in [HOW_TO_RUN.md](HOW_TO_RUN.md).

A GitHub Actions job also makes a forecast every morning at 08:00 EST and attaches it to the run.

## What I'd try next

- Correct the low bias with the last few weeks of errors, chosen on a separate year
- Add humidity-based heat measures for muggy summer days
- Train on archived weather forecasts, so the model learns how wrong they tend to be

Every number here comes from [METRICS.md](METRICS.md). Data: [IESO](https://www.ieso.ca/) and [Open-Meteo](https://open-meteo.com/) (CC BY 4.0).
