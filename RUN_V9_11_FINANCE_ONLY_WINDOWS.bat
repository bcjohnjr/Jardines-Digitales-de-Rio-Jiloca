@echo off
cd /d "%~dp0"
python -m pip install -r requirements.txt || exit /b 1
python portfolio_finance_v9_11.py || exit /b 1
pause
