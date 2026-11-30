@echo off
cd /d "%~dp0"
python -m pip install entsoe-py
if errorlevel 1 exit /b 1
if not defined ENTSOE_API_TOKEN set /p ENTSOE_API_TOKEN=Enter ENTSO-E API token: 
python collect_entsoe_prices_v9_6.py
if errorlevel 1 exit /b 1
python v9_4_referee_economics.py --omie-prices entsoe_es_prices.csv --price-source ENTSOE
if errorlevel 1 exit /b 1
python central_allocation_v9_6.py
if errorlevel 1 exit /b 1
python occupancy_finance_v9_7.py
if errorlevel 1 exit /b 1
python make_v9_7_figures.py
if errorlevel 1 exit /b 1
python verify_v9_7.py
pause
