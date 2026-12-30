# Data notes

## Sources

| Data | Source | Used for |
|---|---|---|
| Hourly Ontario demand, 2021 to today | [IESO public reports](https://reports-public.ieso.ca/public/Demand/), `PUB_Demand_YYYY.csv` | Target and lagged demand |
| Observed hourly weather | Open-Meteo Historical Weather API | Training |
| Weather forecasts as issued 1 and 2 days ahead | Open-Meteo Previous Runs API | Backtest |
| Current weather forecast | Open-Meteo Forecast API | Daily forecast |
| Ontario holidays | Python `holidays` package | Calendar features |

Downloads go to `data/raw` and are never edited. The history starts in 2021 to leave out the first year of COVID, when demand did not follow its normal patterns.

## Daylight saving

IESO reports in Eastern Standard Time all year. There is no missing hour in March and no doubled hour in November, so every day has exactly 24 rows and nothing has to be dropped or averaged. A test checks this for both clock changes.

People do follow the clock, though. In summer, the 5 pm rush is at 4 pm EST. So timestamps stay in EST, but the `hour` feature is converted to local Toronto time.

IESO numbers hours 1 to 24 by when they end. The code stores the start, so hour 1 becomes 00:00.

## Gaps and outliers

- One hour is missing in six years: 1 May 2025, hour 1, the day IESO switched to its new market system. Gaps of up to 3 hours are filled with a straight line. A longer gap stops the program.
- Values outside 8,000 to 30,000 MW are treated as errors and filled the same way. None were found. The real range is 10,426 to 25,646 MW.
- Extreme but real values stay in. The record in this data is 25,646 MW on 14 July 2026 at 36 °C, and hours like that are what the project is about.

## Weather

Toronto, Ottawa and London are averaged using their 2021 metro populations as weights (75%, 18%, 7%).

The backtest does not use observed weather for the hours it predicts, because nobody has that in advance. It uses the archived forecast: the one issued a day ahead for the first 24 hours, and two days ahead for the next 24. Both were issued before the 08:00 run time.
