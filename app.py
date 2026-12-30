"""PeakWatch dashboard. Reads the files in results/, it does no modelling itself."""
import json

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from peakwatch.config import RESULTS

BLUE, ORANGE, INK = "#257de0", "#f47230", "#191919"

st.set_page_config(page_title="PeakWatch", page_icon="⚡", layout="wide")


def read(name, **options):
    return pd.read_csv(RESULTS / name, **options)


def band_chart(table, actual=None, alert_level=None):
    figure = go.Figure()
    figure.add_scatter(x=table.index, y=table["p90"], line_width=0, showlegend=False, hoverinfo="skip")
    figure.add_scatter(
        x=table.index, y=table["p10"], line_width=0, fill="tonexty",
        fillcolor="rgba(37, 125, 224, 0.2)", name="80% interval", hoverinfo="skip",
    )
    figure.add_scatter(
        x=table.index, y=table["p50"], line=dict(color=BLUE, width=2), name="Forecast",
        customdata=table[["p10", "p90"]],
        hovertemplate="%{y:,.0f} MW (%{customdata[0]:,.0f} to %{customdata[1]:,.0f})",
    )
    if actual is not None:
        figure.add_scatter(
            x=table.index, y=actual, line=dict(color=INK, width=1.5), name="Actual",
            hovertemplate="%{y:,.0f} MW",
        )
    if alert_level:
        figure.add_hline(
            alert_level, line=dict(color=ORANGE, dash="dash", width=1.5),
            annotation_text="Alert level", annotation_position="top left",
        )
    figure.update_layout(
        height=380, hovermode="x unified", yaxis_title="Demand (MW)", yaxis_tickformat=",",
        margin=dict(l=0, r=0, t=30, b=0), legend=dict(orientation="h", y=1.12),
    )
    return figure


status = json.loads((RESULTS / "forecast_status.json").read_text())
summary = json.loads((RESULTS / "summary.json").read_text())
forecast = read("forecast.csv", index_col="time", parse_dates=True)
scores = read("scores.csv", index_col="model")

st.title("PeakWatch")
st.write("Hourly electricity demand in Ontario: what to expect today and tomorrow, and when it will peak.")

st.header("48-hour forecast")
st.caption(f"Issued {status['issued']} EST, using demand up to the start of {status['demand_until']}.")
if pd.Timestamp.now() - pd.Timestamp(status["issued"]) > pd.Timedelta(days=1.5):
    st.warning("This forecast is out of date. Run `python -m peakwatch.daily` for a new one.")

for column, day in zip(st.columns(2), status["days"]):
    date = pd.Timestamp(day["date"])
    with column.container(border=True):
        st.metric(f"Peak on {date:%A %d %B}", f"{day['peak_mw']:,} MW", border=False)
        if day["alert"]:
            st.markdown(f":orange-badge[:material/warning: Peak alert] around {day['peak_hour']:02d}:00")
        else:
            st.markdown(f":green-badge[:material/check: No alert] highest around {day['peak_hour']:02d}:00")

st.plotly_chart(band_chart(forecast, alert_level=status["alert_level_mw"]), key="forecast")
st.caption(
    "The alert level is the fifth-highest hour of the last 30 days, and a day gets an alert when its band reaches it. "
    "The shaded band should hold the real value about 8 times out of 10. Times are EST."
)

st.header("Last week: forecast vs actual")
week = read("last_week.csv", index_col="time", parse_dates=True)
error = 100 * (week["p50"] / week["demand"] - 1).abs().mean()
inside = 100 * week["demand"].between(week["p10"], week["p90"]).mean()
st.write(
    f"Each day was forecast the day before. The average miss was **{error:.1f}%**, "
    f"and **{inside:.0f}%** of hours landed inside the band."
)
st.plotly_chart(band_chart(week, actual=week["demand"]), key="last_week")

st.header("Which model is best?")
st.write(
    f"Every model made the same {summary['forecasts']} forecasts, one per day for a year, "
    "trained only on data from before each month."
)
st.dataframe(
    scores.rename(columns={"MAPE": "MAPE (%)", "MAE": "MAE (MW)", "peak_hour_MAE": "Error at daily peak (MW)"}),
    column_config={
        "MAPE (%)": st.column_config.NumberColumn(format="%.2f", help="Average miss as a share of demand"),
        "MAE (MW)": st.column_config.NumberColumn(format="%.0f", help="Average miss in megawatts"),
        "Error at daily peak (MW)": st.column_config.NumberColumn(format="%.0f"),
    },
)
interval, peaks = summary["interval"], summary["peaks"]
with st.container(horizontal=True):
    st.metric("Hours inside the 80% band", f"{interval['coverage']:.1f}%", border=True)
    st.metric(
        "Daily peak hour right, within 1 hour",
        f"{peaks['peak_hour_within_1h']} of {peaks['days']} days", border=True,
    )
    st.metric(
        "Monthly peak days warned a day ahead",
        f"{peaks['monthly_peak_days_caught']} of {peaks['monthly_peak_days']}", border=True,
    )

st.header("Where does it miss?")
by_condition = read("errors_by_condition.csv", index_col="days_type")
by_hour = read("errors_by_hour.csv", index_col="hour")
left, right = st.columns(2)
with left:
    st.subheader("By type of day")
    figure = go.Figure(go.Bar(
        x=by_condition["MAPE"], y=by_condition.index, orientation="h", marker_color=BLUE,
        text=by_condition["MAPE"].map("{:.1f}%".format), customdata=by_condition["days"],
        hovertemplate="%{x:.2f}% over %{customdata:.0f} days<extra></extra>",
    ))
    figure.update_layout(height=320, margin=dict(l=0, r=0, t=10, b=0), xaxis_title="MAPE (%)", bargap=0.4)
    figure.update_yaxes(autorange="reversed")
    st.plotly_chart(figure, key="conditions")
with right:
    st.subheader("By hour of day")
    figure = go.Figure()
    for name, color in (("LightGBM median", BLUE), ("Seasonal naive", ORANGE)):
        figure.add_scatter(
            x=by_hour.index, y=by_hour[name], name=name, line=dict(color=color, width=2),
            hovertemplate="%{y:.2f}%",
        )
    figure.update_layout(
        height=320, margin=dict(l=0, r=0, t=10, b=0), hovermode="x unified",
        xaxis_title="Hour (EST)", yaxis_title="MAPE (%)", yaxis_rangemode="tozero",
        legend=dict(orientation="h", y=1.12),
    )
    st.plotly_chart(figure, key="hours")

st.subheader("Ten worst days")
worst = read("worst_days.csv", parse_dates=["day"])
worst["day"] = worst["day"].dt.strftime("%a %d %b %Y")
worst["holiday"] = worst["holiday"].map({1: "yes", 0: ""})
worst.columns = ["Day", "MAPE (%)", "Mean temperature (°C)", "Holiday", "Average miss (MW, + is too high)"]
st.dataframe(
    worst, hide_index=True,
    column_config={worst.columns[-1]: st.column_config.NumberColumn(format="%+.0f")},
)
