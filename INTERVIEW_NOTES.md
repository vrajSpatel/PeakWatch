# Interview notes

## Terms

- **MAPE:** average miss as a percentage of the real value. 3% on 16,000 MW is about 480 MW.
- **Rolling origin:** pretend to be at a past date, train on what was known, forecast, compare, then move the date forward and repeat.
- **Quantile:** the 90th percentile forecast is a value the real demand should stay under 9 times out of 10.
- **Pinball loss:** the score for a quantile forecast. For the 90th percentile, being too low costs nine times as much as being too high.
- **Coverage:** how often the real value lands inside the band. An 80% band should score about 80%.

## Decisions

**Forecast at midnight, 48 hours ahead.** Each row of the table is one forecast time and one target hour, and all demand features are looked up relative to the forecast time. The usual `shift(24)` leaks for hours 25 to 48, because it would use demand that has not happened yet. For those hours I use the last known day instead.

**Forecast weather in the backtest.** Most demand projects test with the weather that actually happened. I used Open-Meteo's archive of forecasts as they were issued one and two days ahead. With perfect weather, LightGBM scores 2.76% instead of 3.34%, so the easy way would have flattered the result.

**Test year kept apart.** Tree settings and the alert rule were picked on December 2024 to November 2025. The next twelve months were scored once those choices were made.

**Seasonal naive as the baseline.** Same hour last week already captures the daily and weekly rhythm. A model that cannot beat it is not worth running.

**LightGBM over linear regression.** Demand is U-shaped in temperature and the effect changes by hour. Trees pick up those interactions without being told. I also tried predicting the difference and the ratio to last week's average, and both were slightly worse on the validation year.

**SARIMAX on four weeks.** It has a 24-hour season with weather as an input, and is fitted once a month, then updated daily. The long season makes it slow, so it only sees 28 days. It came behind linear regression.

**Calibrated intervals.** The raw quantile models covered only 51% of hours, because they fit the training data too closely. I hold out the last 60 days, measure how far outside the band the real values fall, and widen by that amount. This is conformal prediction, and it brought coverage to 79%.

**Alert on the top of the band.** On the validation year, alerting when the median reached the alert level caught 6 of 30 peak days. Using the 90th percentile caught 17, with more false alarms. A missed peak costs more than a false alarm, so I took the second.

**EST timestamps, local-time hour feature.** IESO uses EST all year, so every day has 24 rows. People follow the clock, so the hour feature uses Toronto time.

**GitHub Actions for the daily job.** A local cron only runs when my laptop is on. Actions is free for public repositories. It attaches the forecast to the run and does not commit, which keeps the history clean. GitHub pauses schedules after 60 days without repository activity.

## Ten questions

1. **Why not a random train/test split?**
   Neighbouring hours are nearly identical, so a random split puts almost the same hour in both sets. The score would look great and mean nothing.

2. **How do you know there is no leakage?**
   A test overwrites all demand after the forecast time with -1 and checks that every feature is unchanged. Another does the same for observed weather, and a third checks that training stops at the cutoff.

3. **Is 3.26% good?**
   It is half the baseline's error, using forecast weather and models refitted only monthly. I would not compare it directly with the operator's own forecast, which has more data and updates through the day.

4. **Where does it fail?**
   Hot days, at 5.2%. It also runs about 2% low on average, and all ten worst days were underestimates between May and September.

5. **Why does it run low, and how would you fix it?**
   Demand has grown, and trees cannot predict above what they have seen. The archived temperatures also run slightly cooler than the observed ones. I would subtract the average error of recent weeks, and test that on a new year, because I found the problem in this one.

6. **Why is the median better than the ordinary LightGBM model?**
   The ordinary one minimises squared error, so extreme days pull it. The median minimises absolute error, which is closer to MAPE.

7. **What does 79% coverage hide?**
   It is an average. Every hour gets the same extra width, so the band was too narrow in June and July (about 58% coverage) and too wide in September and October (over 90%). A margin per season would be the next step.

8. **Why did the alerts catch only 12 of 25?**
   The rule compares tomorrow with the last 30 days, so it is slow when the season turns milder and jumpy when it turns hotter. The low bias in summer also hurts.

9. **What happens if data is missing?**
   Gaps up to three hours are filled with a line. Longer ones stop the program, because a silent guess would end up in the lag features.

10. **What would change in production?**
    Track live error and coverage, alert when they drift, retrain on a schedule, and use several weather forecasts to get an honest spread.
