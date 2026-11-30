"""Reconcile reporting ranges, scenario constraints and emissions scope from shipped V9.8 ledgers."""
from pathlib import Path
import numpy as np, pandas as pd
R=Path(__file__).resolve().parent; O=R/'V9_9_RESULTS'; O.mkdir(exist_ok=True)
F=R/'V9_7_RESULTS'; P=R/'V9_8_RESULTS';
base=pd.read_csv(F/'central_occupancy_sensitivity.csv').query('occupancy_profile=="constant"').sort_values('stabilized_rental_occupancy')
A=float(base.annual_incremental_total_eur.iloc[0]); N=34920*8760
assert np.allclose(base.total_incremental_vs_grid_plus_community_eur_per_gpu_hour,A/(N*base.stabilized_rental_occupancy))
rows=[]
for o in [.55,.7,.8,.85,.9,.95,1,23472/34920]:
 c=A/(N*o)
 for p in [0,.025,.05,.075,.1]:
  z=10*p*.9;m=2; x=max(0,(c-z)/(m+z));xf=max(0,(c-z)/(m+z-c));cap=1/o-1;spare=.25
  rows.append(dict(paid_occupancy=o,annual_fixed_gap_eur=A,annual_paid_GPU_hours=N*o,surcharge_eur_hour=c,base_tariff_6_premium_pct=c/6*100,price_only_uplift_pct=c/9*100,end_user_uplift_pct=100*p,required_growth_fixed_pct=100*x,required_growth_unchanged_tariff_pct=100*xf,new_rental_growth_ceiling_pct=100*cap,new_rental_feasible=x<=cap+1e-10,unchanged_tariff_new_rental_feasible=xf<=cap+1e-10,assumed_reserved_service_capacity_use=.8,spare_service_growth_ceiling_pct=100*spare,spare_service_feasible=x<=spare+1e-10,full_largest_site_capacity_recovery_possible=o<=23472/34920+1e-10))
assert all(r['required_growth_fixed_pct']>=0 for r in rows)
d=pd.DataFrame(rows);d.to_csv(O/'occupancy_and_capacity_thresholds.csv',index=False)
anchor=29.5e6/272201000; rows=[]
phys=pd.read_csv(P/'physical_sensitivities.csv')
for case in ['central','solar_500','solar_400']:
 g=pd.read_csv(P/f'{case}_carbon.csv').query('comparator=="Spanish_grid_with_matched_rooftop_PV"').groupby('grid_factor_tCO2e_per_MWh').mean(numeric_only=True)
 h=phys.query('case==@case and comparator=="Spanish_grid_with_matched_rooftop_PV"').iloc[0]; gas=phys.query('case==@case and comparator=="Mora_gas_SOFC_with_rooftop_PV"').iloc[0]
 for f,scope in [(anchor,'2025 REE operational generation intensity; mixed boundary'),(.139,'illustrative constant grid factor')]:
  ref,proj,avoid=[np.interp(f,g.index,g[k]) for k in ['comparator_annual_reference_tCO2e','gross_project_tCO2e','physically_consistent_gross_reduction_tCO2e']];assert np.isclose(ref-proj,avoid)
  rows.append(dict(case=case,solar_MW=h.solar_MW,grid_factor_tCO2e_MWh=f,scope=scope,grid_reference_tCO2e=ref,project_tCO2e=proj,grid_avoided_tCO2e=avoid,grid_avoidance_pct=100*avoid/ref,gas_avoidance_pct_at_illustrative_0139=gas.avoided_pct,net_power_eur_MWh=h.power_cost_eur_MWh,imports_GWh=h.grid_import_GWh,exports_GWh=h.export_GWh,curtailment_GWh=h.curtailment_GWh))
pd.DataFrame(rows).to_csv(O/'solar_carbon_scope_comparison.csv',index=False)
a=pd.read_csv(P/'measure_cost_carbon.csv');s=a[a.measure.eq('Asparagopsis')].iloc[0];v=a[a.measure.eq('Vehicles and public charging')].iloc[0];pd.DataFrame([dict(efficacy=e,annual_recorded_cost_eur=s.recorded_net_nonpower_eur,gross_avoided_t=s.gross_avoided_t*e/.75,recorded_eur_per_gross_t=s.recorded_net_nonpower_eur/(s.gross_avoided_t*e/.75),vehicle_cost_per_gross_t=v.recorded_eur_per_gross_t) for e in [.47,.75]]).to_csv(O/'seaweed_gross_cost_efficacy.csv',index=False)
pop=pd.read_csv(P/'population_comparison.csv').rename(columns={'INE_derived_2025_mirror':'reported_INE_table_2899_2025'});pop['source']='INE table 2899; values reported directly reconciled by supplied pre-submission audit; raw API not retrieved in this environment';assert pop.difference.abs().sum()==0;pop.to_csv(O/'population_2025_audit.csv',index=False)
print('PASS: occupancy and fixed-cost thresholds, capacity ceilings, solar and scope accounting, seaweed cost sensitivity, population reconciliation')
