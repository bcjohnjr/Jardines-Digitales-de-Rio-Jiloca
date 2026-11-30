@echo off
cd /d "%~dp0"
call RUN_V9_8_WINDOWS.bat || exit /b 1
python revision_audit_v9_9.py || exit /b 1
python make_v9_9_figures.py || exit /b 1
python test_omie_archive_v9_9.py || exit /b 1
