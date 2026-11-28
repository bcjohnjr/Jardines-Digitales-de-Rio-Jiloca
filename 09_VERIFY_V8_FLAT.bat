@echo off
setlocal
set PYTHONDONTWRITEBYTECODE=1
cd /d "%~dp0"
python -u verify_flat_package.py
if errorlevel 1 (pause & exit /b 1)
python -u verify_v8_package.py
if errorlevel 1 (pause & exit /b 1)
echo [PASS] All root package audits passed.
pause
