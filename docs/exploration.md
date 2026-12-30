# What the demand looks like

Charts cover January 2021 to December 2026 and are rebuilt by `run_all.py`.

## Day, week and year

![Average demand by hour, weekday and month](charts/patterns.png)

Demand peaks between 5 and 6 pm in both January and July, but winter also has a morning plateau, while summer climbs steadily through the day. Weekends run about 6% below weekdays. The year has two humps, winter heating and summer cooling, with May the quietest month.

## Temperature

![Demand against temperature](charts/temperature.png)

Demand is lowest at around 15 °C and rises on both sides, more steeply in the heat. A straight line cannot describe a U shape, so the features include heating degrees (below 16 °C) and cooling degrees (above 18 °C) as separate columns.

## Holidays

![Demand change on holidays](charts/holidays.png)

A weekday holiday uses 3% to 9% less electricity than the same weekday in nearby weeks. New Year and Christmas look smaller because the weeks around them are quiet too. There are only a few examples of each holiday, so the model gets one shared holiday flag and one for the day after.
