@echo off
cd /d "%~dp0"
call RUN_V9_10_WINDOWS.bat || exit /b 1
python portfolio_finance_v9_11.py || exit /b 1
