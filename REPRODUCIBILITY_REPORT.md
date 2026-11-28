# Flat-path reproducibility check — 27 November 2026

A complete clean-directory reproduction was performed in a physically separate folder with all required input files copied to the root and no network access. Runtime: 13.8 seconds for the main hourly model on the available Linux CPU, followed by B300 surcharge and label regeneration.

## Result

- 140,256 common hourly time stamps from 2010-01-01 to 2025-12-31 (16 years, including four leap years), ten sites at proportional 4.6 kW IT per resident.
- Both `COMMUNITY_FIRST` and `COMMERCIAL_GREENHOUSE_EXPANSION` scenarios completed; their hourly electric load / heat / cooling and annual emissions/cost records were written directly to ROOT without an `RESULTS/` folder.
- All ten site-level 146 kg produce / 46 kg seafood commitments satisfy the synthetic 15% process-loss yield/sizing identities.
- `B300_NODE_FLEET.csv` yields 31,464 B300 GPUs in 437 liquid-cooled GB300 NVL72 rack equivalents and reserves 12% of the IT allocation for non-DGX equipment.
- The 30 scenario / funding boundary / utilisation surcharge points were generated and passed independent arithmetic checks.
- The user's unchanged `Digital Gardens and Farms Certification Mark.png` displays inside a locally working offline HTML disclosure prototype with a prominent **NOT CERTIFIED** warning.
- SHA-256 output comparison against the archived development snapshot found exact matches for: `SUMMARY_16YEAR_CONDITIONAL.json`, `TEN_SITE_POPULATION_IT_FOOD_AQUACULTURE_VEHICLES.csv`, `COMMUNITY_FIRST_ANNUAL_ECONOMICS.csv`, `COMMUNITY_FIRST_ANNUAL_CO2e_LEDGER.csv`, and `B300_SURCHARGE_SENSITIVITY.csv`.
- `verify_flat_package.py` passed after regeneration.

## Main results (illustrative, not certified)

| Indicator | Community-first | Commercial greenhouse case |
|---|---:|---:|
| Total IT | 64.8968 MW | 64.8968 MW |
| 2010–2025 mean grid imports | 337.3 GWh/year | 392.1 GWh/year |
| 2010–2025 mean grid exports | 11.3 GWh/year | 9.0 GWh/year |
| Modelled heat unserved | 0 GWh/year | 9.07 GWh/year |
| Conditional net avoided CO2e | ~240,294 t/year | ~232,659 t/year |
| Conditional known annual cost | ~€168.90m/year | ~€184.22m/year |

**These values depend on unverified demographic, engineering, GHG, agricultural, financing, grid and fuel assumptions and exclude material cost/LCA categories. They are NOT observed performance and cannot support an absolute 'zero carbon' or 'zero water' claim.**

## Source caveats

Original 16-year weather data are bundled in `weather_hourly_ALL_sites.csv.gz` with the original `WEATHER_PROVENANCE_ORIGINAL.json`. Actual CHE river temperature and station-grade flow data remain absent; the GloFAS modelled flow data in earlier conversations are separate and do not imply consumptive or legal water availability.

## Spectrum-XGS / 2+ geographically redundant VM expansion — reproducibility (27 November 2026)

- Newly modelled conceptual fibre: ten pairs of adjoining municipality nodes with two unverified physical route assumptions, **317.550 km total A+B corridor distance** under the 1.30/1.65 straight-line factors. Actual fibre duct access, right-of-way and diversity remain unmeasured.
- Proposed equipment 4 × 800 Gb/s full-duplex per fibre route per span; **6.4 Tb/s aggregate one-way per span with both routes healthy**. Three synthetic training traffic scenarios: sparse 0.0242 max normal link utilization, moderate 0.4846 normal / 0.9692 single-route loss, dense frontier 4.8461 normal / 9.6923 N-1; the **dense case fails**. These are traffic-matrix abstractions, not measured NCCL efficiency.
- Protected VM serving fraction 10% of GPU equivalents, 3151 critical GPU-equivalent serving placements on distinct remote sites; 15% reserve GPUs at potential destinations. No claim that all 31,464 GPUs or a stateful training job can instantaneously fail over.
- Proportional generator/BESS assumptions: 620 MWh total / 125 MW rated, with 20% unavailable battery reserve; ~6.82 hours at full IT+PUE load (not farm or EV backup). Original facilities and fuel supplies have not been independently validated.
- Conditional two active geo-separate replicas: **99.99526% availability (24.92 minutes/year equivalent downtime)** under assumed local faults and common cause floor. Correlated-failure/warm-recovery sensitivity: **99.96819% (167.29 minutes/year)**. These are *illustrations*, not measured performance or a contract SLA.
- Under the leased-fibre illustrative cost, network annual incremental expenditure is €5.744m/year; for entirely new fibre, €6.736m/year. At 75% utilization of GPUs not reserved as 15% hot spares and 10% collection/royalty, community-first **all-known-network-cost** recovery increases from €0.911782 per GPU-hour (no HA network or spare) to €1.109161 per GPU-hour (leased fibre + spare), still excluding GPU purchases, cloud operations, quoted hardware, storage and many essential costs.
- Full offline model rerun in a separate flat directory `/mnt/data/Jiloca_XGS_V6_CLEAN_REPRO` passed. SHA-256 byte-for-byte comparisons passed for 7 major source-derived outputs including 16-year emissions, costs, ten-site summary, Spectrum-XGS model summary, uptime and GPU surcharge. `verify_xgs_ha.py` and `verify_flat_package.py` passed. Actual Windows hardware runtime, carrier provisioning and NVIDIA GPU certification have **not** been tested.

## V7.1 direct-liquid revision

The full scenario is rerun from `jiloca_circular_model.py` without a centralized heat pump; `triple_comparison_households.py` regenerates the 45°C/55°C thermal check, selected-sector CO₂e headline, 4-year GPU replacements, household in-kind benefit, eco-premium market screens and SpaceX Starmind hypotheses. Final fresh-directory check records are in `REPRODUCIBILITY_V7_1_CLEAN.md`. Flat repo root only.
