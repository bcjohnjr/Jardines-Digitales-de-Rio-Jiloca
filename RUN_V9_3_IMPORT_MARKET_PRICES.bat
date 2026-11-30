@echo off
setlocal
cd /d "%~dp0"
if "%~1"=="" (
  echo Usage: RUN_V9_3_IMPORT_MARKET_PRICES.bat "C:\Prices\OMIE_hourly_2010_2025_UTC.csv"
  echo CSV fields must be timestamp_utc,price_eur_per_MWh with a complete record for every model hour.
  exit /b 2
)
python -u lifecycle_economics_v9_3.py --prices-csv "%~1" || exit /b 1
python make_v9_3_economic_figures.py || exit /b 1
python tests/test_economics_v9_3.py || exit /b 1
