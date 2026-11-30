@echo off
cd /d "%~dp0"
if "%ENTSOE_API_TOKEN%"=="" (
  echo Set ENTSOE_API_TOKEN to your own Transparency Platform token first.
  exit /b 1
)
python -m pip install entsoe-py || exit /b 1
python collect_entsoe_prices_v9_6.py --start 2015 --end 2025 --out entsoe_es_prices.csv || exit /b 1
python price_capture_v9_8.py --prices entsoe_es_prices.csv || exit /b 1
