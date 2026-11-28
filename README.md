# Jiloca Digital Gardens — integrated 10-site energy / carbon research model

**Public research code, not an installed or permitted infrastructure project.**

This repository bundle restores the original weather-driven 10-site dispatch, heat,
agricultural and carbon model prepared for a submission to *Energy & Environment*.
It is based on the integrated code recovered from the earlier **Jiloca Model Builder**
work, **not** a new synthetic weather replacement.

## Run

On Windows 11 / Python 3.11–3.14, extract the package contents directly to the
repository root and run `RUN_INTEGRATED_JOURNAL_REPRODUCTION.bat`, or:

```bash
python -m pip install -r requirements.txt matplotlib
python -u jiloca_circular_model.py
python -u b300_surcharge_certification.py
python -u triple_comparison_households.py
python -u asparagopsis_sensitivity.py
python -u audit_integrated_results.py
python -u make_integrated_journal_figures.py
```

The 2010–2025 Open-Meteo/ECMWF ERA5-Seamless weather archive is included as
`weather_hourly_ALL_sites.csv.gz` (10 sites plus a separately labelled comparison
proxy; daily meteorological variables are reanalysis, **not** river-temperature
sensor data). `WEATHER_PROVENANCE_ORIGINAL.json` records source URLs and units.

The file `CHE_JILOCA_WATER_TEMPERATURES_411.csv` contains the separate **411
observed river/groundwater sample readings** from CHE (359 surface, 52 groundwater).
The CHE sample records are for ecological/water-boundary context and are **not
used as the 45°C GPU coolant inlet**. The seasonal water-temperature module is
supplied separately with the journal/reproducibility package.

## Key scenario parameters and outputs

- 10 nodes, **14,097 provisional residents**, **4.6 kW IT per resident**,
  **64.8462 MW** planned IT. Municipality estimates must be independently verified.
  A different prior population input contains 14,108 people, an 11-person
  discrepancy concentrated in the Caminreal working estimate (606 vs 617).
  The current source case deliberately retains the later 14,097-person input.
- 660 MW PV, 555 MW wind, 620 MWh batteries, 200 MW notional grid import/export,
  125 MW fuel-limited backup, 48 synthetic outage hours per year. No permissions,
  AC power flow or grid-hosting capacity established.
- Liquid-cooled GPUs; 437 GB300 NVL72 racks in financing model at 132 kW
  allocated rack power, **not** 437 × 148 kW. 437 × manufacturer 135 kW TDP
  is **58.995 MW**; total planning IT includes capacity outside that rack subtotal.
- Approximately 45°C direct secondary hot-water preheat plus **an electric
  resistance booster to 60°C sanitary storage** (4.124 GWh/year additional
  hourly electricity, modelled at 98% efficiency). No central heat pump.
- Asparagopsis: 2,100 assumed cattle, 105 kg CH4/head-year, 0.06 kg dry
  feed/head-day, 75% scenario efficacy; **full no-seaweed re-dispatch**, explicit
  cultivation/pumping load and the manure/biogas pathway.
- All unused digester gas is assumed flared at 99% CH4 destruction in addition
  to upstream digester leakage; this is a **screening assumption**, not proof of
  equipment approval. Historical model omitted this disposition.
- Two competing land-use cases: `COMMUNITY_FIRST` and
  `COMMERCIAL_GREENHOUSE_EXPANSION`. The commercial expansion carries a
  **37.84 GWh/year unserved heat** constraint.

Auditable outputs:

- `COMMUNITY_FIRST_ANNUAL_GRID_BACKUP.csv` and
  `COMMUNITY_FIRST_ANNUAL_CO2e_LEDGER.csv`
- `COMMERCIAL_GREENHOUSE_EXPANSION_ANNUAL_GRID_BACKUP.csv` and
  `COMMERCIAL_GREENHOUSE_EXPANSION_ANNUAL_CO2e_LEDGER.csv`
- `ASPARAGOPSIS_EFFICACY_FULL_DISPATCH_SENSITIVITY.csv`, the full no-feed case
- `AUDITED_SCENARIO_RESULTS_2010_2025.csv`, `AUDITED_CARBON_LEDGER_COMPONENTS.csv`
- `INTEGRATED_REPRODUCIBILITY_AUDIT.json`, `Figure_*.tiff`

## Interpretation and caveats

A complete **reproducible scenario model** is now available. The project is **not
validated** as an engineering development or audited community carbon inventory.
The model treats ten sites as an idealized shared electricity bus: site-specific
power flows, firm interconnections, water rights, farm yields, cattle participation,
feed safety/authorization, vendor heat exchangers and full cradle-to-grave
construction emissions remain to be established. The gas SOFC comparator is a
matched nominal electric service proxy, not a measured operating campus or a
verified match in GPU training throughput.

The approximately 82.4% avoided fraction is **conditional on the selected-sector
comparator**; it is not the fraction of total territorial emissions reduced.
No free-food substitution or grid-export displacement credit is counted.
Asparagopsis may NOT be used as marketed EU cattle feed without a lawful product
and use authorization; a modelled efficacy is not a measured farm result.

## GitHub instructions

Upload all files to the repository root at:
`https://github.com/bcjohnjr/Jardines-Digitales-de-Rio-Jiloca`.
The hourly compressed archive is roughly 43 MB, below GitHub's 100 MB per-file hard
limit; check any web-upload limits and use a local Git client if necessary.

For blind peer review, **do not** upload identifying title pages, local usernames,
private data or unrelated project history into anonymous reviewer supplements.
The public GitHub repository does identify its owner; disclose an author-linked
preprint/repository to the journal under its review policy.

The predecessor research code also includes optional orbital and hollow-core
sensitivity files; they are retained for transparency but excluded from the
new article's demonstrated results. Old generated Word manuscripts are not
submission files for the new article.
