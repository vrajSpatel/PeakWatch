# Metrics

Measured on 29 December 2026. Test year: 1 December 2025 to 30 November 2026, scored after all choices were made on the year before it.

IESO can revise its files, so a later run may differ slightly.

## Backtest

`python run_all.py` writes `results/scores.csv` and `results/summary.json`.

| Model | MAPE | MAE (MW) | Error at the daily peak (MW) |
|---|---|---|---|
| Seasonal naive (baseline) | 6.58% | 1,119 | 1,194 |
| Linear regression | 4.15% | 698 | 772 |
| SARIMAX | 4.47% | 756 | 841 |
| LightGBM | 3.34% | 572 | 712 |
| **LightGBM median (published)** | **3.26%** | **559** | **709** |

| Measure | Value |
|---|---|
| Demand history | 6.0 years, hourly |
| Folds | 12 monthly, expanding window |
| Forecasts scored | 365, each 48 hours long |
| Error against the baseline | 50% lower |
| LightGBM MAPE if the weather were known exactly | 2.76% (3.34% with forecast weather) |

## 80% prediction interval

| | Coverage | Average width | Pinball loss |
|---|---|---|---|
| Before calibration | 50.9% | 969 MW | 197 |
| After calibration | 79.2% | 1,795 MW | 179 |

## Peaks, one day ahead

| Measure | Value |
|---|---|
| Daily peak hour exactly right | 193 of 364 days (53%) |
| Daily peak hour within one hour | 304 of 364 days (84%) |
| Average miss on the size of the daily peak | 3.5% |
| Monthly peak days warned in advance | 12 of 25 (48%) |
| Alerts sent | 50, so 38 were false alarms |

A monthly peak day contains at least one of the five highest hours of its month.

## Tuning

`python -m peakwatch.tune` writes `results/tuning.csv`. Validation year: December 2024 to November 2025, four quarterly folds.

| LightGBM setting | MAPE |
|---|---|
| Small trees (15 leaves, 600 rounds) | 3.19% |
| **Medium trees (63 leaves, 600 rounds)** | **3.14%** |
| Medium trees, 1,500 rounds | 3.12% |
| Large trees (127 leaves, 600 rounds) | 3.12% |

## Tests

`python -m pytest`: 18 passed.
