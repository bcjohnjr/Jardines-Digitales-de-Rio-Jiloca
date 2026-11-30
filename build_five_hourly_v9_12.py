"""Rebuild all five hourly schedules, verifying against shipped physical ledgers."""
from pathlib import Path
import json, numpy as np, pandas as pd
import jiloca_circular_model as b
import run_v9_comparators as v
import lifecycle_economics_v9_3 as old
import cooling_hourly_resized as cooling
R=Path(__file__).resolve().parent; O=R/'V9_12_RESULTS'; O.mkdir(exist_ok=True)
def main():
 b.P['renewables'].update(wind_MW=200.,solar_MW=660.)
 b.P['feed_and_biogas'].update(enrolled_cattle=2100,effective_methane_reduction_fraction_scenario=.75)
 s=b.input_sites(); dt,w=b.weather_arrays(s)
 mult=json.loads((R/'V9_RESULTS/V9_ASSUMPTIONS_AND_STATUS.json').read_text())['regional_proxy_speed_factor']; wind=v.wind_with_multiplier(s,w,mult)
 audits=[]
 # Only the selected cooling case contributes to the published electrical load.
 cooling.CASES=[x for x in cooling.CASES if x["id"]=="expanded_55C_3C_Nminus1_quiet_night"]
 for mw in (200,300,400,500,660):
  b.P['renewables']['solar_MW']=float(mw); old.R.update(b.P['renewables']); s=b.input_sites(); pv,_=b.renewable_profiles(s,w)
  h=pd.read_csv(R/'V9_8_RESULTS/hourly_export_schedule.csv.gz') if mw==660 else old.hourly_replay(s,dt,w,pv,wind,'community_first'); h['timestamp_utc']=pd.to_datetime(h.timestamp_utc,utc=True)
  assert len(h)==140256 and h.timestamp_utc.is_unique and h.timestamp_utc.is_monotonic_increasing
  assert (h.timestamp_utc.diff().dropna()==pd.Timedelta(hours=1)).all()
  name='central' if mw==660 else f'solar_{mw}'
  annual=pd.read_csv(R/('V9_8_RESULTS' if mw>=400 else 'V9_10_RESULTS')/f'{name}_annual_dispatch.csv').set_index('year')
  sums=h.groupby('year').sum(numeric_only=True)
  for x,y in [('export_MWh','grid_export'),('import_MWh','grid_import'),('curtailment_MWh','curtailment'),('site_total_load_MWh','load')]:
   err=np.abs(sums[x]-annual[y]); assert err.max()<1e-4,(mw,x,err.max()); audits.append({'solar_MW':mw,'metric':x,'max_annual_abs_error_MWh':err.max(),'years':len(err),'status':'PASS'})
  h['solar_MW']=mw; h.to_csv(O/f'hourly_{mw}.csv.gz',index=False,compression='gzip'); print(mw,'MW validated',flush=True)
 pd.DataFrame(audits).to_csv(O/'hourly_schedule_validation.csv',index=False)
if __name__=='__main__':main()
