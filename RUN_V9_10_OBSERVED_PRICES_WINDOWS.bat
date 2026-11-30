@echo off
cd /d "%~dp0"
python -m pip install -r requirements.txt || exit /b 1
echo Primary ENTSO-E prices 2015-2025. Your API token is not included in the repository.
if not defined ENTSOE_API_TOKEN set /p ENTSOE_API_TOKEN=Enter ENTSO-E API token (leave blank for public OMIE mirror): 
if defined ENTSOE_API_TOKEN (
  call RUN_V9_8_OBSERVED_PRICES_WINDOWS.bat
) else (
  call RUN_V9_9_PUBLIC_OMIE_WINDOWS.bat
)
if errorlevel 1 (
  echo Price retrieval or coverage validation failed. No observed price result may be inferred.
  pause
  exit /b 1
)
echo Return V9_8_RESULTS\observed_price_capture.csv and V9_8_RESULTS\observed_price_coverage.csv for manuscript integration.
pause
