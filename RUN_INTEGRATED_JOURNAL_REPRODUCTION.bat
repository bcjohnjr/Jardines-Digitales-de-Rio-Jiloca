@echo off
setlocal
cd /d "%~dp0"
set PYTHONDONTWRITEBYTECODE=1
python -c "import numpy,pandas,matplotlib" >nul 2>nul
if errorlevel 1 (
  echo Installing modelling and plot requirements...
  python -m pip install -r requirements.txt matplotlib
  if errorlevel 1 exit /b 1
)
echo [1/5] 2010-2025 hourly 10-node dispatch and carbon...
python -u jiloca_circular_model.py || exit /b 1
echo [2/5] GPU/cooling and household scenario reports...
python -u b300_surcharge_certification.py || exit /b 1
python -u triple_comparison_households.py || exit /b 1
echo [3/5] Actual no-seaweed hourly counterfactual and efficacy sensitivity...
python -u asparagopsis_sensitivity.py || exit /b 1
echo [4/5] Independent model and ledger audit...
python -u audit_integrated_results.py || exit /b 1
echo [5/5] Five 600 dpi publication figures...
python -u make_integrated_journal_figures.py || exit /b 1
echo [SUCCESS] Audited results in this folder; Figure_*.tiff
pause
