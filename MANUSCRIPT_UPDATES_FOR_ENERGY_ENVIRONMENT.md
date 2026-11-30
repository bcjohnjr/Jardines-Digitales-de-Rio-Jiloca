# Supported wording for the revised *Energy & Environment* manuscript

The most recent new referee report was not present among the attachments available when this package was built. These edits respond to the three explicit requests in the user's message only. They are **not** a substitute for assessing the full report.

## IT capacity

"The distributed network is designed for 64.8462 MW (~64.85 MW) of aggregate IT capacity, corresponding to 14,097 provisional residents at 4.6 kW IT per resident across ten sites. Because 437 liquid-cooled GB300 NVL72 racks rated at 135 kW account for only 58.995 MW, the residual 5.8512 MW is an unallocated design component and may not be represented as installed GB300 rack capacity until the equipment schedule is reconciled. The 14,097-person planning population awaits independent official municipal verification."

Keep the 64.8462 MW design target. **Do not quietly increase GPU power ratings or inflate rack counts to make the accounting agree.** An installed-equipment balance is an explicit design data gap.

## Gas-comparator identification

"The gas-powered counterfactual is the proposed **DC Malpica AI** campus near Mora (Toledo), advanced by EdgeMode with planned natural-gas solid oxide fuel-cell generation and approximately 60 MWp rooftop photovoltaic capacity. The developers have described 300 MW of planned IT capacity. Our analysis scales the counterfactual's computing service boundary to 64.8462 MW IT, keeping fuel-efficiency, electricity and greenhouse-gas assumptions explicit. No claim is made that the announced 300 MW campus has been constructed, commissioned or audited."

Primary, dated source: SEC exhibit of EdgeMode non-binding offer, 2026:
https://www.sec.gov/Archives/edgar/data/1652958/000168316826005143/edgemode_ex1001.htm

Additional project report:
https://www.datacenterdynamics.com/en/news/edgemode-plans-300mw-natural-gas-powered-data-center-campus-in-toledo-spain/

**Keep 300 MW (announced nameplate) distinct from 64.85 MW (matched service volume).** Do not imply the city of Mora is in the Jiloca corridor or Aragón.

## Wind resource section

"The 555 MW wind fleet is a hypothetical capacity, not a confirmed deployment or a bankable resource estimate. The original 2010–2025 hourly electricity dispatch uses site-coordinate ECMWF ERA5-Seamless 100 m reanalysis winds. Additional 10/50 m NASA POWER/MERRA-2 wind records and nearby AEMET daily station observations are collected as cross-model and observation comparisons, respectively. Neither represents measured 100 m wind at the hypothetical turbine hub locations. The emissions and hourly electricity balances should be rerun under wind-speed bias, rated-power/cut-in/cut-out, wake, availability and siting sensitivities after these validation records are evaluated."

**No new wind-resource data are claimed in this patch note.** Do not change published wind factors before downloading and running the validation code. Report site-to-site differences and the MERRA-2 grid-size limitation; nearby ten-site coordinates may share coarse reanalysis cells.

### Requested full manuscript revision

When the actual latest referee report is attached, assess each comment and update the underlying integrated model, audited figures, manuscript and supplemental code together. For now, changes to headline emissions would be unsupported because no replacement wind data have yet been downloaded.
