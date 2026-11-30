"""Fresh 2010–2025 replay; solar sizing sensitivity, not least-cost optimization."""
from pathlib import Path
import json, numpy as np, pandas as pd
import jiloca_circular_model as b
import run_v9_comparators as v
import v9_4_referee_economics as f
R=Path(__file__).resolve().parent; O=R/'V9_8_RESULTS';O.mkdir(exist_ok=True)
def main():
 p=b.P; p['renewables']['wind_MW']=200.; p['renewables']['solar_MW']=660.
 mult=json.loads((R/'V9_RESULTS/V9_ASSUMPTIONS_AND_STATUS.json').read_text())['regional_proxy_speed_factor'];s=b.input_sites();dt,w=b.weather_arrays(s);wind=v.wind_with_multiplier(s,w,mult);rows=[]
 for name,solar,feedon in [('central',660,True),('no_feed',660,False),('solar_500',500,True),('solar_400',400,True)]:
  p['renewables']['solar_MW']=solar;p['feed_and_biogas']['enrolled_cattle']=2100 if feedon else 0;p['feed_and_biogas']['effective_methane_reduction_fraction_scenario']=.75 if feedon else 0.
  s=b.input_sites();pv,_=b.renewable_profiles(s,w);load,th,ci=b.thermal_and_load(s,dt,w,False);cool,extra=b.run_cooling(s,dt,w,ci,pv_mwp=solar);feed=b.annual_feedstocks(s);d=b.network_dispatch(dt,load+extra,pv,wind,feed);led,att,orig=v.comparable_ledgers(s,dt,pv,wind,d,th,feed,False,cool)
  d.to_csv(O/f'{name}_annual_dispatch.csv',index=False);led.to_csv(O/f'{name}_carbon.csv',index=False);orig.to_csv(O/f'{name}_original_ledger.csv',index=False)
  for cmp in ['Spanish_grid_with_matched_rooftop_PV','Mora_gas_SOFC_with_rooftop_PV']:
   a=led[(led.comparator==cmp)&(led.grid_factor_tCO2e_per_MWh==.139)];gross=a.gross_project_tCO2e.mean();ref=a.comparator_annual_reference_tCO2e.mean();cost=f.pv_asset_cost({'wind':200*f.F['renewables_wind_CAPEX_eur_per_MW'],'solar_PV':solar*f.F['renewables_solar_CAPEX_eur_per_MW']},p['renewables']['battery_MWh']*f.F['battery_CAPEX_eur_per_MWh'],.07)/f.apv(.07);netexport=d.grid_export.mean()*(30*.93-.641653);powcost=cost+d.grid_import.mean()*114-netexport
   rows.append(dict(case=name,solar_MW=solar,wind_MW=200,comparator=cmp,reference_tCO2e=ref,project_tCO2e=gross,avoided_tCO2e=ref-gross,avoided_pct=100*(ref-gross)/ref,grid_import_GWh=d.grid_import.mean()/1000,export_GWh=d.grid_export.mean()/1000,curtailment_GWh=d.curtailment.mean()/1000,unserved_MWh_16yr=d.unserved_MWh.sum(),power_cost_eur_MWh=powcost/d.load.mean()))
  cool.to_csv(O/f'{name}_cooling.csv',index=False)
  pd.DataFrame(rows).to_csv(O/'physical_sensitivities.csv',index=False);print(name,'done',flush=True)
if __name__=='__main__':main()
