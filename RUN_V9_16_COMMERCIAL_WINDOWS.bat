@echo off
cd /d "%~dp0"
python premium_processing_v9_16.py
if errorlevel 1 exit /b 1
python farmer_and_brand_v9_16.py
pause
