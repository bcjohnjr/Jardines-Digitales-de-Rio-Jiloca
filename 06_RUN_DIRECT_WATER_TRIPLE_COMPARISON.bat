@echo off
setlocal
set PYTHONDONTWRITEBYTECODE=1
cd /d "%~dp0"
python -u jiloca_circular_model.py
if errorlevel 1 (echo [FAIL] community model & pause & exit /b 1)
python -u b300_surcharge_certification.py
if errorlevel 1 (echo [FAIL] B300 finance & pause & exit /b 1)
python -u xgs_ha_model.py
if errorlevel 1 (echo [FAIL] XGS/HA & pause & exit /b 1)
python -u triple_comparison_households.py
if errorlevel 1 (echo [FAIL] comparisons & pause & exit /b 1)
python -u orbital_heat_cascade_v8.py
if errorlevel 1 (echo [ERROR] Orbital-heat-cascade V8 failed. & pause & exit /b 1)
python -u hollow_core_fibre_v8.py
if errorlevel 1 (echo [ERROR] Hollow-core fibre sensitivity failed. & pause & exit /b 1)
python -u verify_flat_package.py
if errorlevel 1 (echo [FAIL] flat validator & pause & exit /b 1)
echo [PASS] Complete warm-water direct-liquid no-heat-pump scenario.
pause
