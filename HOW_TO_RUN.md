# How to run PeakWatch

## You need

- Python 3.11 or newer
- Internet, for the demand and weather data (free, no account or API key)

## Run

Windows: double-click `run.bat`. It installs the packages the first time, makes today's forecast and opens the dashboard at http://localhost:8501.

Any system:

```
python -m venv .venv
.venv\Scripts\activate          (Mac or Linux: source .venv/bin/activate)
pip install -r requirements.txt
python -m peakwatch.daily
streamlit run app.py
```

## Other commands

| Command | What it does |
|---|---|
| `python run_all.py` | Rebuilds everything: data, backtest, charts, forecast |
| `python -m peakwatch.tune` | Compares LightGBM settings on the validation year (run `run_all.py` first, it needs the data) |
| `python -m pytest` | Runs the tests |

## Good to know

- The saved results are in the repository, so `streamlit run app.py` works even before you download any data.
- To free up space, delete `.venv` and `data`. Both are created again when needed.
- If Open-Meteo answers "Too many concurrent requests", wait a while and run the command again. Files that already arrived are kept.
- If port 8501 is busy, Streamlit picks the next free one and prints the address.
