@echo off
setlocal
cd /d "%~dp0"
python -m pip install -r requirements.txt || exit /b 1
python -u run_v9_comparators.py || exit /b 1
python community_carbon_attribution_v9_2.py || exit /b 1
python verify_v9_2_attribution.py || exit /b 1
python verify_v9_results.py || exit /b 1
python -u lifecycle_economics_v9_3.py || exit /b 1
python make_v9_3_economic_figures.py || exit /b 1
python tests/test_economics_v9_3.py || exit /b 1
echo.
echo V9.3 audit complete. Tables in V9_3_ECONOMICS.
pause
