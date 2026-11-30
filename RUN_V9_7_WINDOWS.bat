@echo off
cd /d "%~dp0"
python -m pip install -r requirements.txt
if errorlevel 1 exit /b 1
python occupancy_finance_v9_7.py
if errorlevel 1 exit /b 1
python make_v9_7_figures.py
if errorlevel 1 exit /b 1
python verify_v9_7.py
if errorlevel 1 exit /b 1
pause
