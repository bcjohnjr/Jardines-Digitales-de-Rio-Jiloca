@echo off
setlocal
cd /d "%~dp0"
echo JILOCA - INDEPENDENT WIND VALIDATION 2010-2025
echo MERRA-2 NASA POWER 10m and 50m automatically; AEMET observed daily if key supplied.
where py >nul 2>nul
if %ERRORLEVEL% EQU 0 (set "PY=py -3") else (set "PY=python")
%PY% -m pip install -r requirements_wind.txt
if errorlevel 1 goto failed
%PY% -u wind_collect.py --start-year 2010 --end-year 2025
if errorlevel 1 echo NOTE: some or all NASA requests failed. Inspect output\download_manifest.csv
%PY% -u wind_validate.py
if errorlevel 1 goto failed
echo.
echo Finished. See output\download_report.json and output\wind_validation_report.json
echo IMPORTANT: no original ten-site dispatch files have been overwritten.
pause
exit /b 0
:failed
echo An error occurred. Check messages above.
pause
exit /b 1
