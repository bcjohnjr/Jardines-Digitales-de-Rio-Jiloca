@echo off
setlocal
cd /d "%~dp0"
py -m pip install requests pandas tzdata
py omie_collect_v9_4.py --start-year 2018 --end-year 2025 --output OMIE_PRICE_ARCHIVE
if errorlevel 1 echo Some historical OMIE years or days remain unavailable. Read PRICE_COVERAGE_REPORT.json.
echo When OMIE data are available, use:
echo py v9_4_referee_economics.py --omie-prices OMIE_PRICE_ARCHIVE\OMIE_hourly_public_available_UTC.csv
if errorlevel 1 exit /b 1
python central_allocation_v9_6.py
if errorlevel 1 exit /b 1
python occupancy_finance_v9_7.py
if errorlevel 1 exit /b 1
python make_v9_7_figures.py
if errorlevel 1 exit /b 1
python verify_v9_7.py
pause
