# Jiloca integrated dispatch / social dividend / wholesale revenue – V9.4

**Status: reproducible physical and price-stress scenario, not bankable forecast or observed 2010–2025 wholesale-price backtest.**

- 64.8462 MW planned IT across ten sites, 485 site-rounded liquid-cooled NVL72 racks.
- 2010–2025 hourly historical weather is bundled: `weather_hourly_ALL_sites.csv.gz`.
- The full older V9.3 model and its four scenario outputs are preserved.
- Added `v9_4_referee_economics.py`, and resized **200-MW wind** physical dispatch with regional capacity-factor *proxy* (not measured local wind).
- Added 5%, 7%, 9% real WACC, €25/30/40/59 per MWh export-price stresses, and the hypothetical 2026 7% generator tax plus €0.641653/MWh export charge sensitivity. Prices are **NOT real OMIE records**.
- New physical outputs `V9_4_ECONOMICS/` include dispatch, carbon comparators, financial cost splits, dedicated community heat-dependent/independent attribution, and PPA reference comparisons. Added source-level numerical tests.
- The code can also attempt all four designs using `python v9_4_referee_economics.py --all-designs`; the bundled outputs are for the completed resized case.
- To acquire observed prices run `RUN_DOWNLOAD_OMIE_WINDOWS.bat`, then `python v9_4_referee_economics.py --omie-prices OMIE_PRICE_ARCHIVE/OMIE_hourly_public_available_UTC.csv`. The pricing loader accepts fully matched whole years as a *historical sample*, does **not** fill the missing 2010–2017 years, and refuses partially missing years. The public OMIE archive may not contain the full period; older series can be requested directly from the operator.
- Rebuild default resized-wind scenario on Windows: `RUN_V9_4_FINANCE_WINDOWS.bat`; run numerical checks: `python tests/test_v9_4.py`.
- Do not upload the author's project repository URL or author names to double-anonymized peer-review files.

**Limitations:** No supplier quotes for IT racks, transformer sites, cable routes, network access, PVT yield, farm wages/fish feed, verified local wind measurements or observed GPU rents. The carbon model is selected-sector and conditional, not a certified local-government footprint. The 2100-cattle Asparagopsis assumption requires local survey and EU feed regulatory verification. The free-vehicle programme is expensive relative to its assumed in-kind valuation and should be framed as a social dividend, not cost-effective CO₂ avoidance.
