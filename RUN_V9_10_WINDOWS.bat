@echo off
cd /d "%~dp0"
call RUN_V9_9_WINDOWS.bat || exit /b 1
python physical_sensitivities_v9_10.py || exit /b 1
python solar_scope_audit_v9_10.py || exit /b 1
