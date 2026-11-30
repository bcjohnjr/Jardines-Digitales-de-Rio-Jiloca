# Jiloca V9.3 — electricity exports, 25-year renewable LCOE and GPU-financed community

**Status:** prospective economic sensitivity, **not** a business valuation, contracted electricity sale, AEMET wind validation, GPU price quotation, certified PVT performance, carbon-offset sale, or independent energy-market forecast.

## Reproduction — Windows

1. Unzip the complete GitHub archive. **Keep the directory flat:** `assumptions.json`, `weather_hourly_ALL_sites.csv.gz`, `run_v9_comparators.py`, `jiloca_circular_model.py` and the V9.3 scripts live together in the root.
2. Double-click `RUN_V9_3_FULL_WINDOWS.bat` (installs dependencies and reruns the original historical model and the economic overlay).
3. For only the finance overlay on already-shipped V9 RESULTS, run `python lifecycle_economics_v9_3.py && python make_v9_3_economic_figures.py && python tests/test_economics_v9_3.py`.
4. The outputs appear in `V9_3_ECONOMICS/` and `V9_3_FINANCE_FIGURES/`.
5. The optional market-price importer is `RUN_V9_3_IMPORT_MARKET_PRICES.bat "C:\path\OMIE_hourly_2010_2025_UTC.csv"` — **only** for a complete price history. Missing hours cause a clear error, never silent interpolation.

## Input variables and physical dispatch

The model preserves the V9.2 64.8462 MW IT programme, ten separate nodes, **485 site-rounded 135-kW NVL72 racks**, wind fleet 555 MW, PV fleet 660 MW, 620 MWh batteries, and **unapproved** ±200 MW grid trading constraints. Four dispatch scenarios represent community-first/greenhouse expansion crossed with unchanged ERA5 wind/regional Aragón-2024 CF *proxy*. ERA5 weather has 140,256 hourly records (2010–2025). The original code `network_dispatch()` produced annual MWh; the V9.3 `hourly_replay()` reconstructs chronological electricity imports, exports and battery operation. The script **asserts all 16 annual exports, imports and curtailment values match the existing released results within 0.0001 MWh** for each case.

## Lifetime electricity generation cost

Each technology uses discounted **real 2026 EUR** costs and generated MWh over 25 years, with 9% real discount rate. The cost parameters come from existing `assumptions.json`: **wind €1.55m/MW, fixed O&M 2.5% annually; PV €0.73m/MW, fixed O&M 1.6% annually**. Added explicit sensitivities: wind −0.3% yearly generation and 10% capex overhaul in year 15; PV −0.5% yearly generation and 12% capex inverter in year 13. These age/cost assumptions are not supplier quotes. PVT **as an alternative** to the assumed 660-MW baseline PV fleet is tested with 0%, +20%, +40% CAPEX relative to PV **at identical electrical yields, and with no unverified thermal credit**. This does **not** assert all baseline panels are PVT, or that a viable thermal off-take has been shown. Batteries are replaced after 15 years within the community-finance ledger.

The reference global cost context is IRENA 2026, *Renewable Power Generation Costs in 2025*, which reports weighted average utility-scale solar PV near USD 44/MWh and onshore wind near USD 33/MWh. The Jiloca site sensitivities are not IRENA weighted averages and are not comparable without accounting for site wind yield, EUR, cost of capital and grid curtailment. https://www.irena.org/Publications/2026/Jul/Renewable-Power-Generation-Costs-in-2025

## Selling grid exports

The V9.2 fixed **€59/MWh** assumed sale price already produced €27.6m/yr from 467.8 GWh/yr ERA5 exports. The V9.3 price-shape test starts with *unobserved* normalized €59/MWh time-weighted average and tests daytime low prices, evening high prices, and a weekend discount. It reduces ERA5 **export capture** to about **€49.58/MWh** (not a historical OMIE figure), or **€23.19m/year**. The Aragón wind-proxy capture price is about **€54.46/MWh** on **780.6 GWh/year** exports, or **€42.51m/year**. Alternative reference prices €30, €59, €90/MWh and real annual market-price growth −2%, 0%, +2% are shown for 25-year discounted and gross revenues. **Export sales are gross and cannot be added again as a carbon-credit term in V9.2.** No network-fee, curtailment due to negative prices, basis risk, PPA cost, grid upgrade, permit, market balancing or tax charge has been assumed without evidence.

To use *actual* hourly market prices, obtain licensed/reusable hourly Spanish day-ahead price data (e.g. OMIE) that cover **every** timestamp in 2010–2025 UTC; output a UTF-8 CSV with `timestamp_utc,price_eur_per_MWh`. All UTC instants must be unique and matched; data are **not included** in this archive. OMIE official market results and download centre: https://www.omie.es/en/market-results/daily/daily-market/day-ahead-price and https://www.omie.es/en/file-access-list . Its public file archive currently describes a rolling six-year window; older years may require a data request.

## Community-funding premium — NOT base GPU rental tariff

The premium is **incremental to the GPU rental price**. The accounted community portion includes nonprofit EV/PHEV vehicles (12-year replacement), charging, greenhouses, recirculating aquaculture, Asparagopsis, digestion, digestate and drying, relevant O&M, paid rural sales, and the community electricity fraction of shared renewable and battery expenditure, grid purchases and grid exports. Shared electricity use is allocated **pro rata by the non-IT fraction of simulated demand**, not by running a second community-only optimization. The main 55% occupancy assumption is **34,920 nominal GPU slots** (=485 ×72), with 8760 offered hours per year. Additional utilization cases are 35% and 75%. Grid-export proceeds are allocated at 0%, pro-rata, or 100% in alternative scenarios. Electricity price growth is also −2%, 0%, +2% real.

Main ERA5 case: **€0.415 per billed GPU-hour** at 55% occupancy and pro-rata export allocation. Aragón wind proxy: **€0.404/GPU-hour**. These recover *known, included* community costs under a 9% real discount rate over 25 years and do not establish bankability. At 35% occupancy the ERA5 case is ~€0.652/GPU-hour; at 75% ~€0.304/GPU-hour.

**Unpriced items cannot be assumed zero:** land, consenting, transmission network upgrade, rural salaries, farm feed, distribution, insurance, tax, financing constraints, and real GPU operation. A missing-cost grid tests added €0/100/300 million capex with €0/10/30 million annual O&M (separate `MISSING_COMMUNITY_COST_SENSITIVITY.csv`). A separate **illustrative only** rack-hardware price of €4.2 million/rack with four-year refresh is shown as a capital component of the underlying GPU rental charge and is **never** represented as an OEM contract price.

## Generated files

- `V9_3_ECONOMICS/RENEWABLE_LIFETIME_LCOE_25Y.csv` — 10 technology/wind cases.
- `V9_3_ECONOMICS/COMMUNITY_GPU_PREMIUM_SENSITIVITY_25Y.csv` — 324 conditional charging scenarios.
- `V9_3_ECONOMICS/EXPORT_REVENUE_25YEAR_PRICE_SCENARIOS.csv` — 36 discounted/gross export-revenue cases.
- `V9_3_ECONOMICS/MISSING_COMMUNITY_COST_SENSITIVITY.csv` — 54 missing-cost stress cases.
- `V9_3_ECONOMICS/*_YEARLY_HOURLY_PRICE_CAPTURE.csv` — four 16-year reconciliation and price-capture tables.
- `V9_3_ECONOMICS/FINANCE_AUDIT_AND_ASSUMPTIONS.json` — model provenance, assumed costs and limitations.
- `V9_3_FINANCE_FIGURES/Figure_07…09` — PNG and 600-dpi TIFF.

## Submission integrity

- The **GitHub source archive is public-author material**, not intended for double-anonymous review.
- The anonymous reviewer archive contains manuscripts, figures, tables and supplementary document **without author-only files**, but cannot guarantee anonymity once linked from a public author-associated GitHub repository. Consider an anonymous review deposit if the publisher allows it.
- V9.3 is **finance sensitivity**, not validated engineering profitability or evidence of municipal carbon neutrality. It does not modify the V9.2 carbon totals or the Asparagopsis model.
