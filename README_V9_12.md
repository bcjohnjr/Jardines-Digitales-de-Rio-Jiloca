# V9.12 — five-portfolio price-ready release

**Status: NO OBSERVED MARKET PRICES AVAILABLE IN THIS RELEASE.** The V9.11 hypothetical-price results remain valid within their stated assumptions. No fabricated prices are included. Network name resolution/download attempts failed for the public market-price sources in the execution environment; the data collection routines require a connected computer and have not completed a live retrieval here.

## Run the five-portfolio price backtest

Double-click `RUN_V9_12_OBSERVED_PRICES_WINDOWS.bat`. It uses a locally supplied `observed_es_prices.csv` if present; otherwise it attempts ENTSO-E if `ENTSOE_API_TOKEN` is set, then Fraunhofer Energy-Charts (no token), then the OMIE-derived public mirror. It uses the precomputed five hourly schedules, not a new physical simulation. Python 3 and internet access are required to install dependencies/download prices. On failure, inspect the raw-source coverage report and obtain a complete CSV using the alternate route. The optional token can be set locally in a command prompt (`set ENTSOE_API_TOKEN=...`); never upload it. To select a source manually:

```
python -m pip install pandas numpy requests tzdata pyarrow entsoe-py
python collect_public_prices_v9_12.py --route energy-charts --start 2015 --end 2025
python price_capture_v9_12.py --prices observed_es_prices.csv --source "Fraunhofer ISE Energy-Charts ES day-ahead prices"
```

Alternative collector: `python collect_public_prices_v9_12.py --route omie-mirror --start 2023 --end 2025`. Authenticated collector: `python collect_entsoe_native_v9_12.py`. The official market source is OMIE (Spanish bidding zone); ENTSO-E provides the corresponding transparency series. Energy-Charts and the public mirror are retrieval routes; verify provenance and annual averages against official OMIE/REE before publication. URLs: https://api.energy-charts.info/ ; https://transparency.entsoe.eu/ ; https://www.omie.es/ ; https://huggingface.co/datasets/hsilvosa/omie-electricity . The normalized CSV must have `timestamp_utc` with explicit timezone, `price_eur_per_MWh`, and preferably `duration_minutes` (60 or 15). It must contain at least one complete UTC year overlapping 2010–2025. All five portfolios are evaluated on exactly the same complete years; incomplete years are excluded, never interpolated. Hourly averages after the quarter-hour transition are an approximation; native 15-minute prices are preferred.

Outputs under `OBSERVED_V9_12/`: annual_capture_and_finance.csv; portfolio_rank_and_surcharge.csv; price_coverage.csv; provenance.json; STATUS.txt. Return this folder, the normalized observed_es_prices.csv and the raw source/provenance files for manuscript integration. Results are ex-post merchant screens, not physical redispatch or project-specific observed transactions; historical nominal market prices are applied to forward cost assumptions (not inflation-normalized); imports held at €114/MWh, generation tax/fee modeled at 7% and €0.641653/MWh. Carbon accounting is not rerun. No actual observations are claimed until validated and reviewed.

## Reproduction

`V9_12_RESULTS/hourly_{200,300,400,500,660}.csv.gz` contains 140,256 rows each (701,280 total), for 2010–2025. Columns include timestamp, year, modeled imports, exports, curtailment and local load. Annual reconciliation covers 5 portfolios × 16 years × 4 metrics (320 comparisons). `build_five_hourly_v9_12.py` reproduces these schedules from the shipped weather, cooling and physical model; it reuses and checks the existing 660 MW schedule. `test_price_capture_v9_12.py` tests all 5 × 4 × 7 cases with **synthetic test values only**, rejects incomplete and duplicate intervals, checks DST and quarter-hour signs, and reproduces the matched flat-price case. `portfolio_finance_v9_11.py` remains the reproducible hypothetical-price reference. No previously reported physical, carbon, community or reliability results are removed.
