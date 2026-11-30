# Jiloca independent wind-resource validation — automatic downloader

**Purpose.** Add independent *validation* data to the existing ten-site, 2010–2025 model without destroying or silently replacing its verified ERA5-Seamless hourly weather inputs.

## Run (Windows 11)

1. Unzip **this entire `wind_validation` directory** into the root of your existing Jiloca GitHub repository, alongside `sites.csv` and `weather_hourly_ALL_sites.csv.gz`. If no baseline archive is alongside it, a `sites.csv` snapshot is included here and NASA downloads still work, but the ERA5 comparisons will be marked unavailable.
2. Double-click `RUN_WIND_DOWNLOAD_AND_VALIDATION.bat`.
3. All ten Jiloca coordinates are processed for **2010–2025**, automatically, without browser navigation or login. Re-running resumes from cached annual responses.
4. Optionally add an AEMET OpenData API key in `wind_validation/AEMET_API_KEY.txt` (one line, no quotes). The same batch file then auto-selects five nearby weather stations and retrieves their observed historical **daily** wind speed for 2010–2025 using two six-month requests per year, consistent with AEMET daily API limits. Do not upload the key to GitHub. You may instead set the `AEMET_API_KEY` environment variable. AEMET key instructions: https://opendata.aemet.es/centrodedescargas/obtencionAPIKey
5. Inspect `output/download_report.json` **and** `output/download_manifest.csv`. Successful catalogue/API calls are not equivalent to valid readings. Failures are reported and any completed years are preserved.

To validate existing data without downloading, run `python wind_validate.py` after copying prior outputs into `output`.

## Automatically generated files

- `raw/nasa_power/<site>/<year>.json`: exact, provenance-preserved NASA JSON (public hourly reanalysis). Repeated runs reuse these unless `--refresh` is specified.
- `raw/aemet/station_inventory.json` and `raw/aemet/daily/<code>/<year>_H1|H2.json`: original AEMET daily observations if key provided.
- `output/nasa_power_hourly_wind_2010_2025.csv.gz`: UTC hourly wind speeds at 10 and 50 m.
- `output/nasa_power_daily_wind.csv`: normalized daily speeds at 10 and 50 m.
- `output/aemet_nearby_station_inventory.csv`: matched AEMET stations and nearest-site distance.
- `output/aemet_observed_daily_wind.csv`: *observed* daily station wind (`velmedia`, m/s).
- `output/nasa_power_coverage.csv`: completeness for each site/year, including missing-year detection.
- `output/wind_bias_validation.csv`: per-site ERA5-vs-NASA bias, MAE, RMSE, correlation; optional station comparisons.
- `output/download_manifest.csv`: SHA-256, source, status, filename and row counts.
- `output/wind_validation_report.json`: definitions and caveats.

## Sources and interpretation

**Existing input:** Open-Meteo's `era5_seamless` 2010–2025 wind at 100 m (`WEATHER_PROVENANCE_ORIGINAL.json`, original Jiloca model). Its winds come from ECMWF ERA5; it is reanalysis, not meteorological-mast observations.

**Additional model check:** NASA POWER hourly WS10M and WS50M, derived from MERRA-2, a distinct reanalysis. This is a useful *cross-model* sensitivity check, not independent site-level ground truth. NASA's native near-surface meteorology resolution is ~0.5°×0.625°; multiple nearby villages can share a grid cell. The 50 m NASA output **must not be treated as measured 100 m turbine-hub wind**. Comparison at 50 m uses a log-linear power-law interpolation of the *existing* 10 m and 100 m ERA5 speeds; wind-shear assumptions and complex terrain remain unresolved.

**Observed-data check:** AEMET daily climatological station wind `velmedia`, in m/s, normally measured at station standard height. A key is required; measurement heights, local orography, station distance, and station availability vary. These daily records must **not** be substituted for an hourly hub-height wind series. The station selector picks five closest valid listed stations; poor temporal coverage is reported rather than silently filled.

**Unresolved before relying on 555 MW wind:** appropriate turbine locations and rotor/hub heights, terrain and elevation corrections, measured mast/LiDAR or bankable resource assessments, annual and hourly wake/shadow losses, land and environmental permissions, actual grid connection, long-term wind variability and power-curve uncertainty. The model's notional wind capacity is an **assumption** until these are documented.

## Model and comparator identification

- **Jiloca Digital Gardens**: 14,097 provisional residents × 4.6 kW IT per resident = **64.8462 MW (~64.85 MW) planned IT**. This figure is not the same as the capacity of the 437 GB300 NVL72 racks at 135 kW (58.995 MW); the remaining ~5.85 MW must be justified as separate installed IT capacity or corrected in a future audited design.
- **Named comparator**: **DC Malpica AI 300 MW**, a *proposed* EdgeMode/Bloom Energy natural-gas SOFC campus in **Mora, Toledo, Spain**, with planned 60 MWp rooftop PV. Use the same ~64.85 MW IT service volume when comparing energy and carbon, not the entire 300 MW of proposed gas-campus IT nameplate.
- **Wind fleet:** existing Jiloca scenario is **555 MW planned wind** with 660 MW planned PV, 200 MW notional grid connection, 620 MWh batteries. The collector does not modify these inputs or claim permitting and commissioned generation.

Original SEC non-binding EdgeMode document: https://www.sec.gov/Archives/edgar/data/1652958/000168316826005143/edgemode_ex1001.htm
NASA POWER API: https://power.larc.nasa.gov/docs/services/api/temporal/hourly/
NASA POWER sources: https://power.larc.nasa.gov/docs/methodology/data/sources_meteorology/
AEMET OpenData: https://www.aemet.es/es/datos_abiertos/AEMET_OpenData

## Verify / smoke-test (no external services)

```
python -m unittest discover -s tests -v
```

This test only exercises parsers, schema checks, comparison arithmetic and cached-data handling. It does **not** prove availability or download success on public services; inspect the real output manifests after a live run.

## Command-line options

```
python -u wind_collect.py --start-year 2010 --end-year 2025 --sleep 1.2
python -u wind_collect.py --start-year 2024 --end-year 2024
python -u wind_collect.py --comparator  # include the Mora weather proxy as a 11th point
python -u wind_validate.py --baseline "C:\\path\\weather_hourly_ALL_sites.csv.gz"
python -u wind_validate.py --baseline "C:\\path\\Jiloca_GitHub_Integrated_Model_Source_Weather_2026-11-28.zip"
```

**Public API rate limits:** default requests are serial, with a polite delay and exponential backoff; this can take time. Failed years can be retried without losing earlier files. Never disable or bypass an access restriction or repeatedly hammer a service returning 429.

**AEMET key is secret.** `.gitignore` excludes `AEMET_API_KEY.txt`, raw responses, outputs, and temporary files. If you want public research replication, publish reviewed source-response snapshots and manifests after checking source licences and data-use terms.
