@echo off
setlocal
set PYTHONDONTWRITEBYTECODE=1
cd /d "%~dp0"
python -u b300_surcharge_certification.py
if errorlevel 1 (echo [ERROR] Calculation failed. & pause & exit /b 1)
python -u xgs_ha_model.py
if errorlevel 1 (echo [ERROR] XGS/HA modeling failed. & pause & exit /b 1)
python -u verify_xgs_ha.py
if errorlevel 1 (echo [ERROR] XGS audit failed. & pause & exit /b 1)
python -u verify_flat_package.py
pause
