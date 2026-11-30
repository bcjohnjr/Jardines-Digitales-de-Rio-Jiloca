"""Observed-price capture with complete UTC hours; price-taking ex-post export withholding, not redispatch."""
from pathlib import Path
import argparse,json,numpy as np,pandas as pd
R=Path(__file__).resolve().parent;O=R/'V9_8_RESULTS';O.mkdir(exist_ok=True)
def schedule():
 import jiloca_circular_model as b, run_v9_comparators as v, lifecycle_economics_v9_3 as old
 b.P['renewables'].update(wind_MW=200.,solar_MW=660.);s=b.input_sites();dt,w=b.weather_arrays(s);pv,_=b.renewable_profiles(s,w);mult=json.loads((R/'V9_RESULTS/V9_ASSUMPTIONS_AND_STATUS.json').read_text())['regional_proxy_speed_factor'];wind=v.wind_with_multiplier(s,w,mult);h=old.hourly_replay(s,dt,w,pv,wind,'community_first');a=pd.read_csv(O/'central_annual_dispatch.csv').set_index('year');z=h.groupby('year').sum(numeric_only=True);assert np.allclose(z.export_MWh,a.grid_export) and np.allclose(z.import_MWh,a.grid_import) and np.allclose(z.curtailment_MWh,a.curtailment);h.to_csv(O/'hourly_export_schedule.csv.gz',index=False,compression='gzip');return h
def main():
 p=argparse.ArgumentParser();p.add_argument('--prices');p.add_argument('--rebuild-schedule',action='store_true');a=p.parse_args();f=O/'hourly_export_schedule.csv.gz';h=schedule() if a.rebuild_schedule or not f.exists() else pd.read_csv(f)
 if not a.prices:print('NO_OBSERVED_HOURLY_PRICES: schedule ready; no capture price asserted');return
 h.timestamp_utc=pd.to_datetime(h.timestamp_utc,utc=True);p=pd.read_csv(a.prices);p.timestamp_utc=pd.to_datetime(p.timestamp_utc,utc=True,errors='raise');p.price_eur_per_MWh=pd.to_numeric(p.price_eur_per_MWh,errors='raise');assert not p.timestamp_utc.duplicated().any();assert np.isfinite(p.price_eur_per_MWh).all();assert (p.timestamp_utc.dt.floor('h')==p.timestamp_utc).all();h=h.merge(p[['timestamp_utc','price_eur_per_MWh']],on='timestamp_utc',how='left',validate='one_to_one');rows=[];audit=[]
 for y,g in h.groupby('year'):
  missing=g.price_eur_per_MWh.isna().sum();audit.append(dict(year=y,missing_hours=missing,expected_hours=len(g),complete=missing==0));
  if missing:continue
  q=g.price_eur_per_MWh;e=g.export_MWh; sold=e[q>0].sum();rec=(e*q).sum();positive=(e[q>0]*q[q>0]).sum();rows.append(dict(year=y,mean_spot_eur_MWh=q.mean(),potential_export_MWh=e.sum(),sold_MWh=sold,extra_zero_price_curtailment_MWh=e[q==0].sum(),extra_negative_price_curtailment_MWh=e[q<0].sum(),unrestricted_gross_receipts_eur=rec,positive_only_gross_receipts_eur=positive,unrestricted_capture_eur_MWh=rec/e.sum(),realized_capture_per_sold_MWh=positive/sold if sold else np.nan,realized_receipts_per_potential_MWh=positive/e.sum(),nonpositive_hours=(q<=0).sum(),original_curtailment_MWh=g.curtailment_MWh.sum()))
 pd.DataFrame(audit).to_csv(O/'observed_price_coverage.csv',index=False)
 if not rows:raise SystemExit('No complete observed years; no capture results generated')
 pd.DataFrame(rows).to_csv(O/'observed_price_capture.csv',index=False);print('Complete observed years:',len(rows))
if __name__=='__main__':main()
