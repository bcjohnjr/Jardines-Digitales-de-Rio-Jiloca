@echo off
setlocal
cd /d "%~dp0"
py -m pip install -r requirements.txt
py v9_4_referee_economics.py
if errorlevel 1 (echo Economic analysis failed & pause & exit /b 1)
echo DONE: V9_4_ECONOMICS\FINANCE_SCENARIOS.csv
pause
