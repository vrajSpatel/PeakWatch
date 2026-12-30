@echo off
rem Double-click to get today's forecast and open the dashboard.
cd /d "%~dp0"

if not exist .venv\Scripts\streamlit.exe (
    echo Installing packages, this happens only the first time...
    python -m venv .venv || goto :error
    .venv\Scripts\python -m pip install -q -r requirements.txt || goto :error
)

echo Updating the forecast, about a minute...
.venv\Scripts\python -m peakwatch.daily || echo Could not update, showing the last saved forecast.

.venv\Scripts\python -m streamlit run app.py
exit /b

:error
echo Install failed. Check that Python 3.11 or newer is installed.
pause
exit /b 1
