from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
RESULTS = ROOT / "results"
DOCS = ROOT / "docs"

FIRST_YEAR = 2021
HORIZON = 48
SEED = 42

# Tuning looks only at the validation year. The test year is scored once, at the end.
VALIDATION = (pd.Timestamp("2024-12-01"), pd.Timestamp("2025-12-01"))
TEST = (pd.Timestamp("2025-12-01"), pd.Timestamp("2026-12-01"))

# Weights are 2021 census metro populations.
CITIES = {
    "Toronto": (43.65, -79.38, 6.20),
    "Ottawa": (45.42, -75.70, 1.49),
    "London": (42.98, -81.25, 0.54),
}
WEATHER = ["temperature_2m", "relative_humidity_2m", "wind_speed_10m", "cloud_cover"]
