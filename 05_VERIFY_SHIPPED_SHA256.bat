@echo off
setlocal
set PYTHONDONTWRITEBYTECODE=1
cd /d "%~dp0"
python -u verify_sha256_manifest.py
if errorlevel 1 (echo [ERROR] Files differ from release SHA-256 list. & pause & exit /b 1)
echo [SUCCESS] Shipped file digests match.
pause
