"""Static charts for the README and the notes in docs/."""
import matplotlib
import pandas as pd

from .config import DOCS
from .features import calendar

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

BLUE, ORANGE, INK, GREY = "#257de0", "#f47230", "#191919", "#666666"
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
plt.rcParams.update({
    "font.size": 10, "text.color": INK, "axes.labelcolor": GREY,
    "xtick.color": GREY, "ytick.color": GREY, "axes.edgecolor": "#cccccc",
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#eeeeee", "axes.axisbelow": True,
    "axes.titlelocation": "left", "axes.titleweight": "bold", "lines.linewidth": 2,
    "legend.frameon": False,
})


def save(figure, name):
    folder = DOCS / "charts"
    folder.mkdir(parents=True, exist_ok=True)
    figure.tight_layout()
    figure.savefig(folder / f"{name}.png", dpi=130)
    plt.close(figure)


def exploration(demand, weather):
    days = calendar(demand.index)
    gw = demand / 1000
    workday = (days["weekday"] < 5) & (days["holiday"] == 0)

    figure, axes = plt.subplots(1, 3, figsize=(12, 3.6))
    for season, months, color in (("January", [1], BLUE), ("July", [7], ORANGE)):
        chosen = workday & days["month"].isin(months)
        axes[0].plot(gw[chosen].groupby(days["hour"][chosen]).mean(), color=color, label=season)
    axes[0].set(title="Average workday", xlabel="Hour (local time)", ylabel="Demand (GW)")
    axes[0].legend()
    weekday = gw.groupby(days["weekday"]).mean()
    axes[1].bar(DAYS, weekday, color=BLUE, width=0.6)
    axes[1].set(title="Average by weekday")
    month = gw.groupby(days["month"]).mean()
    axes[2].bar(month.index, month, color=BLUE, width=0.6)
    axes[2].set(title="Average by month", xlabel="Month", xticks=range(1, 13))
    save(figure, "patterns")

    temp = weather["temperature_2m"].reindex(demand.index)
    figure, axis = plt.subplots(figsize=(7, 4))
    afternoon = workday & days["hour"].between(16, 19)
    axis.scatter(temp[afternoon], gw[afternoon], s=6, color=BLUE, alpha=0.25, linewidths=0)
    middle = gw[afternoon].groupby(temp[afternoon].round()).agg(["median", "size"])
    axis.plot(middle.loc[middle["size"] >= 10, "median"], color=ORANGE, label="Median")
    axis.set(title="Workdays, 4 to 8 pm", xlabel="Temperature (°C)", ylabel="Demand (GW)")
    axis.legend()
    save(figure, "temperature")

    daily = gw.resample("D").mean()
    info = days.resample("D").agg({"holiday": "max", "weekday": "first"})
    # compare each weekday holiday with the same weekday one week before and after
    dates = info.index[(info["holiday"] == 1) & (info["weekday"] < 5)]
    week = pd.Timedelta(days=7)
    dates = [d for d in dates if d - week in daily.index and d + week in daily.index]
    normal = pd.Series({d: (daily[d - week] + daily[d + week]) / 2 for d in dates})
    change = 100 * (daily[dates] / normal - 1)
    names = {1: "New Year", 2: "Family Day", 3: "Good Friday", 4: "Good Friday", 5: "Victoria Day",
             7: "Canada Day", 9: "Labour Day", 10: "Thanksgiving", 12: "Christmas, Boxing Day"}
    change = change.groupby(change.index.month.map(names)).mean().sort_values(ascending=False)
    figure, axis = plt.subplots(figsize=(7, 3.6))
    bars = axis.barh(change.index, change, color=BLUE, height=0.6)
    axis.bar_label(bars, fmt="%.0f%%", padding=4, color=GREY)
    axis.set(title="Demand on weekday holidays", xlabel="Change from the same weekday in nearby weeks (%)")
    axis.margins(x=0.12)
    axis.grid(axis="y", visible=False)
    save(figure, "holidays")
    return change


def forecast_example(predictions, start, days=7):
    tomorrow = predictions[predictions["horizon"] >= 24]
    week = tomorrow[start : start + pd.Timedelta(days=days) - pd.Timedelta(hours=1)]
    figure, axis = plt.subplots(figsize=(11, 4))
    axis.fill_between(week.index, week["p10"] / 1000, week["p90"] / 1000,
                      color=BLUE, alpha=0.2, linewidth=0, label="80% interval")
    axis.plot(week["p50"] / 1000, color=BLUE, label="Forecast made the day before")
    axis.plot(week["demand"] / 1000, color=INK, linewidth=1.5, label="Actual")
    axis.set(title=f"Ontario demand, week of {start:%d %B %Y}", ylabel="Demand (GW)")
    axis.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%a %d %b"))
    axis.legend(ncols=3, loc="lower center", bbox_to_anchor=(0.5, -0.27))
    save(figure, "forecast_week")


def errors(by_condition, by_hour):
    figure, axes = plt.subplots(1, 2, figsize=(12, 3.8))
    bars = axes[0].barh(by_condition.index[::-1], by_condition["MAPE"][::-1], color=BLUE, height=0.6)
    axes[0].bar_label(bars, fmt="%.1f%%", padding=4, color=GREY)
    axes[0].set(title="Error by type of day", xlabel="MAPE (%)")
    axes[0].margins(x=0.12)
    axes[0].grid(axis="y", visible=False)
    axes[1].plot(by_hour["LightGBM median"], color=BLUE, label="LightGBM median")
    axes[1].plot(by_hour["Seasonal naive"], color=ORANGE, label="Seasonal naive")
    axes[1].set(title="Error by hour of day", xlabel="Hour (EST)", ylabel="MAPE (%)", ylim=(0, None))
    axes[1].legend()
    save(figure, "errors")
