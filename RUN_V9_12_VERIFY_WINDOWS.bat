@echo off
cd /d "%~dp0"
python -m pip install pandas numpy requests tzdata
if errorlevel 1 exit /b 1
python test_price_capture_v9_12.py
pause
