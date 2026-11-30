@echo off
cd /d "%~dp0"
python -m pip install -r requirements.txt
if errorlevel 1 exit /b 1
python v9_4_referee_economics.py --all-designs
if errorlevel 1 exit /b 1
python central_allocation_v9_6.py
if errorlevel 1 exit /b 1
python occupancy_finance_v9_7.py
if errorlevel 1 exit /b 1
python make_v9_7_figures.py
if errorlevel 1 exit /b 1
python verify_v9_7.py
pause
