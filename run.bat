@echo off
REM Run OBV MACD plot using the project venv (no need to activate or have Python on PATH)
cd /d "%~dp0"
"%~dp0.venv\Scripts\python.exe" run_obv_macd.py --symbol NFLX --period 1y --interval 1d --vwma-n 30
pause
