# V9.14 integrated expansion replay

Run from this directory after installing requirements.txt:

```text
python integrated_agriculture_v9_14.py --case heat_max
python integrated_agriculture_v9_14.py --case starter
python integrated_agriculture_v9_14.py --case balanced
python integrated_agriculture_v9_14.py --case extended_storage
python integrated_agriculture_v9_14.py --emergency
python spectrum_xgs_v9_14.py
python expansion_summary_v9_14.py
```

Four independent greenhouse/RAS configurations and five solar sizes; each uses the original 2010–2025 weather records. The case commands update the shared result files; emergency and summary commands run after all four cases. The new results are in V9_14_RESULTS. The old community-first ledgers are retained separately. Older manifest files describe historical releases; consult the package-level SHA256_V9_14.csv for the current inventory.

The 960 finance scenarios use fixed grid procurement and hypothetical export tariffs; the 960 emergency-inclusive rows add provision for finite biogas storage, boilers and a residual heat-cost screen. The stress screen is not a new fully coupled outage dispatch. CO2 reuse and food profitability are sensitivity estimates; no CO2 revenue or sequestration credit is booked. RAS area is facility floor area rather than tank surface. Yield assumptions are not validated against light or growth trials. Fibre geometry and rates are engineering scenarios, not a surveyed or contracted network. The original V9.12 price kit backtests only community-first schedules. No observed price capture and no expanded full lifecycle inventory are claimed.
