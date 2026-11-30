@echo off
setlocal
if exist "%~dp0OBSERVED_V9_12\STATUS.txt" del "%~dp0OBSERVED_V9_12\STATUS.txt"
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (set "PY=python") else (set "PY=py")
%PY% -m pip install pandas numpy requests tzdata pyarrow entsoe-py
if errorlevel 1 goto failed
if exist observed_es_prices.csv (
 echo A normalized price CSV already exists. Using it; review its provenance.
 set "SOURCE=User supplied normalized Spanish day-ahead market prices"
 goto calculate
)
if defined ENTSOE_API_TOKEN (
 %PY% collect_entsoe_native_v9_12.py
 if not errorlevel 1 (
  set "SOURCE=ENTSO-E Transparency Platform ES A44"
  goto calculate
 )
)
%PY% collect_public_prices_v9_12.py --route energy-charts
if not errorlevel 1 (
 set "SOURCE=Fraunhofer ISE Energy-Charts ES day-ahead prices"
 goto calculate
)
%PY% collect_public_prices_v9_12.py --route omie-mirror --start 2023 --end 2025
if errorlevel 1 goto failed
set "SOURCE=OMIE marginalpdbc via hsilvosa public mirror"
:calculate
%PY% price_capture_v9_12.py --prices observed_es_prices.csv --source "%SOURCE%"
if errorlevel 1 goto failed
 echo SUCCESS. Return the OBSERVED_V9_12 folder and observed_es_prices.csv, plus the PRICE_SOURCE_RAW or ENTSOE_NATIVE_RAW provenance files.
 pause
 exit /b 0
:failed
 echo FAILED. No validated observed-price ranking has been produced by this run.
 pause
 exit /b 1
