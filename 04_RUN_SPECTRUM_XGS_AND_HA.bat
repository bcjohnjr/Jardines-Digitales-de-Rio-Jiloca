@echo off
setlocal
set PYTHONDONTWRITEBYTECODE=1
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (echo [ERROR] Python 3 not found on PATH. & pause & exit /b 1)
python -u xgs_ha_model.py
if errorlevel 1 (echo [ERROR] XGS/HA simulation failed. & pause & exit /b 1)
python -u verify_xgs_ha.py
if errorlevel 1 (echo [ERROR] XGS/HA audit failed. & pause & exit /b 1)
python -u verify_flat_package.py
if errorlevel 1 (echo [ERROR] Full flat verification failed. & pause & exit /b 1)
echo [SUCCESS] Network, backup, training and rental surcharge tables updated in ROOT.
pause
