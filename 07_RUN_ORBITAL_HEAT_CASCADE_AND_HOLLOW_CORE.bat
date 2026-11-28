@echo off
setlocal
set PYTHONDONTWRITEBYTECODE=1
cd /d "%~dp0"
python -c "import numpy,pandas" >nul 2>nul
if errorlevel 1 (
  python -m pip install -r requirements.txt
  if errorlevel 1 (echo [ERROR] Model requirements install failed & pause & exit /b 1)
)
python -u orbital_heat_cascade_v8.py
if errorlevel 1 (echo [ERROR] Orbital and heat cascade failed & pause & exit /b 1)
python -u hollow_core_fibre_v8.py
if errorlevel 1 (echo [ERROR] Hollow-core sensitivity failed & pause & exit /b 1)
python -u verify_v8_package.py
if errorlevel 1 (echo [ERROR] V8 audit failed & pause & exit /b 1)
echo [PASS] V8 data model complete, same flat directory.
pause
