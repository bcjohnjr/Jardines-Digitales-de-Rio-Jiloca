@echo off
setlocal
set PYTHONDONTWRITEBYTECODE=1
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (echo [ERROR] Python not found on PATH. & pause & exit /b 1)
python -c "import numpy,pandas" >nul 2>nul
if errorlevel 1 (
  echo [INFO] Installing model requirements for this Python interpreter...
  python -m pip install -r requirements.txt
  if errorlevel 1 (echo [ERROR] Dependency installation failed. & pause & exit /b 1)
)
python -u jiloca_circular_model.py
if errorlevel 1 (echo [ERROR] Full model failed. & pause & exit /b 1)
python -u b300_surcharge_certification.py
if errorlevel 1 (echo [ERROR] Surcharge calculation failed. & pause & exit /b 1)
python -u xgs_ha_model.py
if errorlevel 1 (echo [ERROR] Spectrum-XGS/HA modeling failed. & pause & exit /b 1)
python -u triple_comparison_households.py
if errorlevel 1 (echo [ERROR] Comparator and household model failed. & pause & exit /b 1)
python -u verify_xgs_ha.py
if errorlevel 1 (echo [ERROR] XGS verification failed. & pause & exit /b 1)
python -u orbital_heat_cascade_v8.py
if errorlevel 1 (echo [ERROR] Orbital-heat-cascade V8 failed. & pause & exit /b 1)
python -u hollow_core_fibre_v8.py
if errorlevel 1 (echo [ERROR] Hollow-core fibre sensitivity failed. & pause & exit /b 1)
python -u verify_flat_package.py
if errorlevel 1 (echo [ERROR] Validation failed. & pause & exit /b 1)
echo [SUCCESS] All outputs generated alongside code at the same root.
pause
