@echo off
cd /d "%~dp0"
python -m pip install -r requirements.txt
if errorlevel 1 exit /b 1
python central_allocation_v9_6.py
if errorlevel 1 exit /b 1
python provider_demand_v9_6.py
if errorlevel 1 exit /b 1
python make_v9_6_figures.py
if errorlevel 1 exit /b 1
python verify_v9_6.py
pause
