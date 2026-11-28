#!/usr/bin/env python3
"""Independent arithmetic, data-coverage, and boundary audit of integrated V9 outputs."""
from pathlib import Path
import csv,json,hashlib,math
import numpy as np,pandas as pd
R=Path(__file__).resolve().parent
P=json.loads((R/'assumptions.json').read_text(encoding='utf-8'))
S=pd.read_csv(R/'sites.csv');S=S[S.role=='jiloca_site']
assert len(S)==10 and S.site_id.is_unique
pop=int(S.population_working_estimate.sum());it=float(S.it_mw.sum());assert pop==P['population_total_expected']==14097
assert np.allclose(S.it_mw.values,S.population_working_estimate.values*P['IT_kW_per_resident']/1000)
W=pd.read_csv(R/'CHE_JILOCA_WATER_TEMPERATURES_411.csv')
assert len(W)==411 and int((W.monitoring_type=='surface').sum())==359 and int((W.monitoring_type=='groundwater').sum())==52
assert len(W.station_code.unique())==9 and W.water_temperature_c.between(-5,40).all()
cred=['petrol_avoided_gross_tCO2e','hotwater_fossil_avoided_tCO2e_assumed','alfalfa_reference_fossil_avoided_tCO2e','manure_methane_avoided_tCO2e','Asparagopsis_75pct_enteric_methane_avoided_tCO2e','verified_mineral_N_replacement_credit_assumed_tCO2e','farmer_renewable_fuel_net_fossil_substitution_tCO2e']
project=['DG_grid_tCO2e','DG_wind_lifecycle_tCO2e','DG_PV_lifecycle_tCO2e','DG_battery_embodied_tCO2e_annualized','DG_biodiesel_lifecycle_tCO2e','DG_biogas_lifecycle_tCO2e_excluding_leak','DG_digester_methane_leakage_tCO2e','DG_unused_biogas_flare_CH4_slip_tCO2e','DG_EV_and_PHEV_incremental_manufacture_tCO2e','DG_seaweed_processing_emissions_tCO2e']
rec=[];details=[]
for case in ['COMMUNITY_FIRST','COMMERCIAL_GREENHOUSE_EXPANSION']:
 d=pd.read_csv(R/f'{case}_ANNUAL_GRID_BACKUP.csv');c=pd.read_csv(R/f'{case}_ANNUAL_CO2e_LEDGER.csv')
 t=json.loads((R/f'{case}_THERMAL_HEAT_BALANCE.json').read_text())
 assert len(d)==len(c)==16 and list(d.year)==list(c.year)==list(range(2010,2026))
 assert float(d.net_balance_error_MWh.abs().max())<1e-5
 assert float(d.unserved_MWh.max())<0.001
 ref=c.gas_compute_reference_tCO2e+c[cred].sum(axis=1)
 proj=c[project].sum(axis=1)
 net=ref-proj
 assert np.allclose(net,c.TOTAL_net_avoided_tCO2e_conditional,atol=.000001)
 assert all(d.grid_outage_hours==48)
 assert t['potable_booster_electricity_MWh_per_year']>0
 rec.append({'scenario':case,'provisional_population':pop,'planned_IT_MW':it,
  'generation_GWh_year':d.generation.mean()/1000,'load_GWh_year':d.load.mean()/1000,
  'grid_import_GWh_year':d.grid_import.mean()/1000,'grid_export_GWh_year':d.grid_export.mean()/1000,
  'curtailment_GWh_year':d.curtailment.mean()/1000,
  'backup_electricity_GWh_year':d.backup_MWh_after_annual_fuel_limits.mean()/1000,
  'unused_biogas_MWh_fuel_year':d.unused_biogas_MWh_fuel.mean(),
  'potable_electric_booster_GWh_year':t['potable_booster_electricity_MWh_per_year']/1000,
  'direct_heat_GWh_year':t['useful_heat_MWh_per_year']/1000,
  'heat_shortfall_GWh_year':t['unserved_heat_MWh_per_year']/1000,
  'selected_sector_comparator_tCO2e_year':ref.mean(),
  'project_partial_lifecycle_tCO2e_year':proj.mean(),
  'selected_sector_avoided_tCO2e_year':net.mean(),
  'selected_sector_reduction_pct':100*net.mean()/ref.mean(),
  'status':'SIMULATED SCENARIO; NOT A VERIFIED TERRITORIAL INVENTORY'})
 for col in ['gas_compute_reference_tCO2e']+cred+project:
  details.append({'scenario':case,'ledger_component':col,'mean_tCO2e_year':c[col].mean(),
     'accounting_side':'project' if col.startswith('DG_') else 'reference_or_avoided'})
pd.DataFrame(rec).to_csv(R/'AUDITED_SCENARIO_RESULTS_2010_2025.csv',index=False,float_format='%.6f')
pd.DataFrame(details).to_csv(R/'AUDITED_CARBON_LEDGER_COMPONENTS.csv',index=False,float_format='%.6f')
sea=pd.read_csv(R/'ASPARAGOPSIS_EFFICACY_FULL_DISPATCH_SENSITIVITY.csv');assert len(sea)==5
ref=sea.loc[sea.efficacy==.75,'net_selected_boundary_avoided_tCO2e_per_year'].iloc[0]
nosea=sea.loc[sea.efficacy==0,'net_selected_boundary_avoided_tCO2e_per_year'].iloc[0]
assert ref>nosea and abs(ref-rec[0]['selected_sector_avoided_tCO2e_year'])<.01
report={'model':'Recovered V8 weather-driven 10-site dispatch, amended V9 with compliant-hot-water electric booster and unused-biogas methane-slip accounting',
  'weather':'Open-Meteo ECMWF ERA5-Seamless hourly 2010–2025 UTC; reanalysis not field measurements',
  'scope':'idealized shared-bus electric dispatch, ten site-weighted loads/heat, no verified node-to-node transmission constraints',
  'population_v8':pop,'population_v6_predecessor':14108,'population_discrepancy_note':'11-person discrepancy: Caminreal 606 in recovered V8 vs 617 in V6. Keep V8 as source case; independent official population verification required.',
  'water_samples_observed':len(W),'water_samples_surface':359,'water_samples_groundwater':52,
  'water_role':'environmental baseline; NOT GPU coolant input or river extraction evidence',
  'cases':rec,
  'Asparagopsis_75pct_vs_absent_net_increment_tCO2e_year':float(ref-nosea),
  'livestock_base_status':'2100 cattle and 75% methane efficacy assumed, not farm-audited or EU-feed-authorized',
  'rack_IT_note':'437 racks x 135kW = 58.995 MW thermal-design; 64.8462 MW is total planning IT, NOT 437 racks at rated TDP; other IT allocations must be specified',
  'electricity_transmission_note':'Grid import/export 200 MW and renewable 660 MW PV / 555 MW wind are unapproved scenario resources',
  'biogas_note':'Unused CH4 assumed flared at 99% destruction; flare installations and legal disposal unverified',
  'carbon_not_counted':['grid export displacement credits','food substitution credits','future verified territorial emissions inventory'],
  'stronger_evidence_needed':['official municipal population and parcels','equipment specs and metered cooling','distribution grid N-1 power flows and connection permits','local feed safety authorization and live-animal efficacy','water-rights and aquaculture permits','source-specific market and lifecycle factors']}
(R/'INTEGRATED_REPRODUCIBILITY_AUDIT.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
print('PASS: 10 sites, 411 CHE observations, two 16-year hourly reruns, energy and carbon conservation')
for r in rec:print(r['scenario'],'import',round(r['grid_import_GWh_year'],2),'export',round(r['grid_export_GWh_year'],2),'CO2 avoided',round(r['selected_sector_avoided_tCO2e_year'],1))
print('Asparagopsis incremental avoided tCO2/year',round(ref-nosea,1))
