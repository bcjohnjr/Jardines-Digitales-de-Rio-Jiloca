@echo off
cd /d "%~dp0"
python physical_sensitivities_v9_8.py || exit /b 1
python finance_and_audit_v9_8.py || exit /b 1
python price_capture_v9_8.py --rebuild-schedule || exit /b 1
python make_v9_8_figures.py || exit /b 1
if exist entsoe_es_prices.csv python price_capture_v9_8.py --prices entsoe_es_prices.csv
