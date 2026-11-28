@echo off
setlocal
set PYTHONDONTWRITEBYTECODE=1
cd /d "%~dp0"
python -c "import docx" >nul 2>nul
if errorlevel 1 (
  python -m pip install -r requirements.documents.txt
  if errorlevel 1 (echo [ERROR] Word document requirements install failed & pause & exit /b 1)
)
python -u build_v8_journal_documents.py
if errorlevel 1 (echo [ERROR] Manuscript generation failed & pause & exit /b 1)
python -u verify_v8_package.py
if errorlevel 1 (echo [ERROR] audit failed & pause & exit /b 1)
echo [PASS] Spanish and English anonymous documents and centered author pages generated.
pause
