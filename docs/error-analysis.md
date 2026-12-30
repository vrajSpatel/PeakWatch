# Where the forecast misses

These numbers are for the LightGBM median, the forecast that gets published, over the test year (December 2025 to November 2026). MAPE is the average miss as a percentage of the real demand.

![Error by type of day and by hour](charts/errors.png)

| Type of day | Days | LightGBM median | Seasonal naive |
|---|---|---|---|
| Ordinary days | 304 | 3.2% | 6.4% |
| Hot days (28 °C or more) | 20 | 5.2% | 11.1% |
| Cold days (-8 °C or less) | 29 | 2.2% | 5.1% |
| Holidays | 14 | 4.1% | 9.8% |
| Clock change days | 2 | 3.0% | 9.6% |

A hot day is judged by its highest hour and a cold day by its average, both from the forecast weather.

## Heat is the hard part

July (5.4%) and August (4.8%) are the worst months, and January (2.1%) is the best. Air conditioning reacts sharply to temperature, so a small weather mistake becomes a large demand mistake. Cold days are easier, probably because much of Ontario heats with gas.

The week of the yearly record shows it:

![Forecast and actual demand in the record week](charts/forecast_week.png)

On 14 July the forecast made the day before said 23.5 GW and the real peak was 25.6 GW, above the band. The next day it was too high.

The band has the same problem. It held 79% of hours over the year, but only about 58% in June and July, and over 90% in September and October.

## It runs low

On average the forecast is 2.1% too low, and all ten of the worst days were underestimates between May and September. Two likely reasons:

- Demand is growing (from an average of 15.3 GW in 2021 to 16.7 GW in 2026), and tree models cannot predict levels they have not seen.
- The archived one-day-ahead temperatures are about 0.6 °C lower than the observed ones used for training.

I found this in the test year, so I did not tune it away. Doing that and quoting the same test year would make the result look better than it is.

## The weather forecast matters

With the real weather instead of the forecast, the LightGBM point model's MAPE drops from 3.34% to 2.76%. About a sixth of its error comes from the weather forecast.

## Holidays and clock changes

Holidays are harder than ordinary days, with only a few of each to learn from. Clock changes cause no visible problem, but two days are too few to say more.
