# CURRENT RELEASE: V9.7
Use README_V9_7.md and RUN_V9_7_WINDOWS.bat for the current commercial occupancy model. The remainder of this README describes archived engineering workflow and legacy financial assumptions.

# Jiloca ten-site model V9.1 — reproducible scenario study

## Scope and caution
This is a forward-looking research simulation, NOT a measured data-centre deployment, siting consent, or greenhouse-gas inventory. The 64.8462 MW network is a population-weighted IT *target*, not installed IT. Site-specific rack rounding yields 485 × 135 kW rated racks with 65.475 MW nameplate. The proposed DC Malpica AI 300 MW in Mora, Toledo is the named prospective gas-SOFC comparison; models compare an equivalent 64.8462 MW IT service, not an entire 300 MW campus.

## Run (Windows or Linux)
- `RUN_V9_FULL_WINDOWS.bat` or `python -m pip install -r requirements.txt && python run_v9_comparators.py && python verify_v9_results.py && python make_v9_figures.py`
- `VERIFY_SHIPPED_WINDOWS.bat` checks supplied V9_RESULTS without rerunning 16-year dispatch.
- `RUN_INDEPENDENT_WIND_DOWNLOAD.bat` starts NASA POWER and optional AEMET wind collection. It does NOT silently overwrite the original weather file.

## Inputs
The *original* 140,256-hour 2010–2025 UTC `weather_hourly_ALL_sites.csv.gz` is included unchanged. The CHΕ `TEM_AG` file contains 411 observed environmental temperature samples. `assumptions.json` defines an unapproved 555 MW wind and 660 MW PV fleet, 200 MW grid import/export limits, a 620 MWh battery, ten settlements, population of 14,097 and 2,100 assumed cattle. The original 105 kg CH4/head-year factor is for a high-emission herd scenario, not an audited local cattle inventory.

## Wind resource
Two wind cases: `unadjusted_ERA5` (original, with 8.49% 16-yr wind CF), and `regional_REE_2024_anchor_sensitivity`, a 1.466× wind-speed **sensitivity** calibrated to the Aragón-wide 2024 fleet average ~23.05%. REE 2024: 11,458 GWh wind generation, 5,659 MW wind installed. **Never label this as a locally measured correction.** The extra wind produces substantial curtailment and exports; site anemometry, terrain, turbine curves and grid access remain unresolved.

## Carbon boundary
- `Mora_gas_SOFC_with_rooftop_PV`: proposed gas reference, fixed equivalent IT and rooftop PV.
- `Spanish_grid_with_matched_rooftop_PV`: matched IT/PV, grid factor sensitivity.
- `Spanish_grid_without_rooftop_PV`: supplemental grid-only comparator.
- `physically_consistent_gross_reduction_tCO2e`: all generation lifecycle charged, no export credit.
- `site_consumption_allocated_reduction_tCO2e`: **alternative allocation** of renewable lifecycle to locally retained MWh, not a physical whole-project inventory.
- `export_credit_reduction_tCO2e_CONSEQUENTIAL_SENSITIVITY`: gross plus hypothetical marginal grid-displacement value of exports, **not an additional addable benefit**.
The original `grid_average_tCO2e_per_MWh_scenario=0.139` remains an assumption, and the 0.258 factor is a different-method 2025 consumer electricity-mix labeling figure, not a directly comparable lifecycle inventory coefficient. Do not call either a measured lifecycle factor.

## Research limits
No per-node AC grid power-flow, N-1 grid reliability study, formal interconnection, site permits or logged renewable actual output. The 2,100-cattle Asparagopsis scenario is conditional and not EU feed-authorized for ordinary routine use. Source assumptions about PUE, PV and SOFC emissions, farm returns and heat grades require external audit.

## Sources
- REE 2024 wind generation https://www.sistemaelectrico-ree.es/es/2024/informe-de-energias-renovables/viento/generacion-viento
- REE wind installed https://www.sistemaelectrico-ree.es/es/2024/informe-del-sistema-electrico/potencia-instalada
- SEC non-binding gas complex https://www.sec.gov/Archives/edgar/data/1652958/000168316826005143/edgemode_ex1001.htm
- NASA POWER wind https://power.larc.nasa.gov/docs/services/api/temporal/hourly/

## GitHub
Git's command-line client or GitHub Desktop is recommended. `weather_hourly_ALL_sites.csv.gz` is about 43 MB: above the GitHub *browser upload* per-file limit but below the standard 100-MB Git limit. Use a normal `git add / git commit / git push` rather than website drag-and-drop for this file. Keep weather licensing/provenance notes.


## V9.2: jointly reported IT and local-community emissions

Run `python community_carbon_attribution_v9_2.py` after `python run_v9_comparators.py`, followed by `python verify_v9_2_attribution.py`. These produce `V9_RESULTS/V9_2_IT_COMMUNITY_CARBON_ANNUAL.csv` (128 rows), `V9_2_IT_COMMUNITY_CARBON_SUMMARY.csv`, and the detailed community-source and attribution-method records. `RUN_V9_FULL_WINDOWS.bat` executes all steps.

The **headline** remains the selected-sector **combined** production-boundary difference, including both matched IT operations and local rural services. The community component is **already in that total**, and must not be added again. Direct and shared lifecycle costs are allocated to IT/community activities by electricity-load share plus explicit rural-incremental charges. This is a declared accounting *attribution*, not a standalone causal experiment, site observation, or forecast of verified municipal reductions. Export displacement is excluded from the headline. All 2010–2025 original weather inputs are unchanged.


## V9.3 Lifetime power economics and GPU community surcharge
Run `RUN_V9_3_FULL_WINDOWS.bat`, or after the 2010–2025 model is reproduced run `python lifecycle_economics_v9_3.py && python make_v9_3_economic_figures.py && python tests/test_economics_v9_3.py`. See `README_V9_3_FINANCE.md` for exact pricing, 25-year cash-flow, PVT sensitivity and data limitations. Hourly prices are hypothetical unless the user supplies a complete timestamp-aligned OMIE file.
