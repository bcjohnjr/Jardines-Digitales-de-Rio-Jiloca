@echo off
cd /d "%~dp0"
python -m pip install -r requirements.txt pyarrow || exit /b 1
python collect_omie_archive_v9_9.py || exit /b 1
python price_capture_v9_8.py --prices omie_archive_es_prices.csv || exit /b 1
