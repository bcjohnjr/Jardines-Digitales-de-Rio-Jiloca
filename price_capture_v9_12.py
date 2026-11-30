"""Five-portfolio ex-post merchant backtest. No imputed prices, no redispatch.
Input: UTC timestamp_utc, price_eur_per_MWh, optional duration_minutes (60 or 15).
Raw 15-min inputs are preferred after Spanish 2025 market transition. Hourly inputs
are treated as hour-average scenarios, not native quarter-hour dispatch.
"""
from pathlib import Path
import argparse, hashlib, json
import numpy as np
import pandas as pd
R=Path(__file__).resolve().parent
MW=(200,300,400,500,660); OCC=(.55,.70,.80,.85,.90,.95,1.)
FEE=.641653; TAX=.07; BUY=114.; SLOTS=34920

def intervals(p):
 p=p.copy(); t=p.timestamp_utc.astype(str)
 if not t.str.contains(r'(?:Z|[+-]\d\d:\d\d|[+-]\d{4})$',regex=True).all(): raise ValueError('Explicit timezone required')
 p['timestamp_utc']=pd.to_datetime(t,utc=True,format='mixed',errors='raise')
 p['price_eur_per_MWh']=pd.to_numeric(p.price_eur_per_MWh,errors='raise')
 if not np.isfinite(p.price_eur_per_MWh).all(): raise ValueError('Nonfinite price')
 if 'duration_minutes' not in p: p['duration_minutes']=60
 p['duration_minutes']=pd.to_numeric(p.duration_minutes,errors='raise'); assert p.duration_minutes.isin([15,60]).all()
 p=p.sort_values('timestamp_utc'); assert p.timestamp_utc.is_unique
 assert (p.timestamp_utc.dt.second==0).all() and (p.timestamp_utc.dt.microsecond==0).all() and (p.timestamp_utc.dt.minute%p.duration_minutes==0).all()
 end=p.timestamp_utc+pd.to_timedelta(p.duration_minutes,unit='m'); assert (p.timestamp_utc.iloc[1:].to_numpy()>=end.iloc[:-1].to_numpy()).all(), 'Overlapping intervals'
 p['hour']=p.timestamp_utc.dt.floor('h'); p['w']=p.duration_minutes/60.; q=p.price_eur_per_MWh
 p['gross']=q*p.w; p['positive_gross']=q.clip(lower=0)*p.w; p['positive_w']=p.w*(q>0); p['zero_w']=p.w*(q==0); p['negative_w']=p.w*(q<0); p['net_opt_w']=p.w*(q*(1-TAX)>FEE); p['net_opt_receipt']=np.maximum(q*(1-TAX)-FEE,0)*p.w; p['quarter_w']=p.w*(p.duration_minutes==15)
 h=p.groupby('hour').agg({c:'sum' for c in ['w','gross','positive_gross','positive_w','zero_w','negative_w','net_opt_w','net_opt_receipt','quarter_w']}); assert np.allclose(h.w,1), 'Incomplete delivery hour'; return h

def ratio(a,b): return a/b if b else np.nan

def compute(p,root=R):
 h=intervals(p); base=pd.read_csv(root/'V9_11_RESULTS/portfolio_finance_sensitivity.csv').query('export_price_hypothetical_eur_MWh==30 and paid_occupancy==0.9').set_index('solar_MW')
 audit=[]; annual=[]
 for y in range(2010,2026):
  idx=pd.date_range(f'{y}-01-01',f'{y+1}-01-01',freq='h',inclusive='left',tz='UTC'); g=h.reindex(idx); missing=int(g.w.isna().sum()); audit.append(dict(year=y,expected_hours=len(idx),matched_hours=len(idx)-missing,missing_hours=missing,complete=missing==0,native_quarter_hours_equivalent=g.quarter_w.sum()))
 years=[a['year'] for a in audit if a['complete']]
 for mw in MW:
  s=pd.read_csv(root/f'V9_12_RESULTS/hourly_{mw}.csv.gz'); s['timestamp_utc']=pd.to_datetime(s.timestamp_utc,utc=True); s=s.set_index('timestamp_utc'); assert s.index.is_unique and len(s)==140256
  b=base.loc[mw]; assets=b.annual_equivalent_assets_eur; community=b.community_nonpower_eur_yr
  for y in years:
   idx=pd.date_range(f'{y}-01-01',f'{y+1}-01-01',freq='h',inclusive='left',tz='UTC'); g=h.loc[idx]; d=s.loc[idx]; e=d.export_MWh; exp=e.sum(); gross=(e*g.gross).sum(); pos=(e*g.positive_gross).sum(); sold=(e*g.positive_w).sum(); zero=(e*g.zero_w).sum(); neg=(e*g.negative_w).sum(); netopt=(e*g.net_opt_receipt).sum(); opt_sold=(e*g.net_opt_w).sum(); assert np.isclose(exp,sold+zero+neg)
   # No assumed tax credit on negative sales; charge fee on sold energy. Same fee/tax scenario as V9.11.
   receipts={'unrestricted':gross-TAX*pos-FEE*exp,'positive_only':pos*(1-TAX)-FEE*sold,'net_positive':netopt,'flat_30_matched':exp*(30*(1-TAX)-FEE)}
   load=d.site_total_load_MWh.sum(); imp=d.import_MWh.sum(); grid=load*BUY
   for policy,net in receipts.items():
    sales={'unrestricted':exp,'positive_only':sold,'net_positive':opt_sold,'flat_30_matched':exp}[policy]; withheld=exp-sales; power=assets+BUY*imp-net; gap=power-grid+community
    annual.append(dict(year=y,solar_MW=mw,policy=policy,mean_spot_eur_MWh=g.gross.mean(),potential_export_MWh=exp,sold_MWh=sales,extra_zero_price_curtailment_MWh=zero if policy in ('positive_only','net_positive') else 0,extra_negative_price_curtailment_MWh=neg if policy in ('positive_only','net_positive') else 0,extra_low_positive_price_curtailment_MWh=max(0,sold-opt_sold) if policy=='net_positive' else 0,total_extra_curtailment_MWh=withheld,original_curtailment_MWh=d.curtailment_MWh.sum(),unrestricted_gross_receipts_eur=gross,positive_only_gross_receipts_eur=pos,unrestricted_capture_eur_MWh=ratio(gross,exp),positive_only_capture_per_sold_MWh=ratio(pos,sold),net_export_receipts_eur=net,annual_equivalent_assets_eur=assets,local_load_MWh=load,imports_MWh=imp,import_cost_eur=imp*BUY,annual_net_power_cost_eur=power,net_power_cost_eur_MWh=power/load,grid_procurement_eur=grid,community_nonpower_eur_yr=community,incremental_finance_gap_eur_yr=gap))
 return pd.DataFrame(audit),pd.DataFrame(annual)

def summarize(a):
 rows=[]
 for (mw,pol),g in a.groupby(['solar_MW','policy']):
  n=len(g); gap=g.incremental_finance_gap_eur_yr.mean(); power=g.annual_net_power_cost_eur.sum()/g.local_load_MWh.sum()
  for occ in OCC:
   c=gap/(SLOTS*8760*occ)
   rows.append(dict(solar_MW=mw,policy=pol,years=';'.join(map(str,g.year)),n_years=n,mean_spot_eur_MWh=np.average(g.mean_spot_eur_MWh,weights=[8784 if pd.Timestamp(f'{y}-01-01').is_leap_year else 8760 for y in g.year]),gross_capture_eur_MWh=ratio(g.unrestricted_gross_receipts_eur.sum(),g.potential_export_MWh.sum()),positive_only_capture_eur_sold_MWh=ratio(g.positive_only_gross_receipts_eur.sum(),(g.potential_export_MWh-g.extra_zero_price_curtailment_MWh-g.extra_negative_price_curtailment_MWh).sum()) if pol in ('positive_only','net_positive') else np.nan,potential_export_MWh_yr=g.potential_export_MWh.mean(),sold_MWh_yr=g.sold_MWh.mean(),extra_zero_MWh_yr=g.extra_zero_price_curtailment_MWh.mean(),extra_negative_MWh_yr=g.extra_negative_price_curtailment_MWh.mean(),extra_low_positive_MWh_yr=g.extra_low_positive_price_curtailment_MWh.mean(),net_export_receipts_eur_yr=g.net_export_receipts_eur.mean(),net_power_cost_eur_MWh=power,power_premium_eur_MWh=power-BUY,incremental_finance_gap_eur_yr=gap,paid_occupancy=occ,paid_gpu_hours_yr=SLOTS*8760*occ,surcharge_eur_paid_GPU_hour=c,premium_pct_at_eur6=100*c/6))
 r=pd.DataFrame(rows); assert np.allclose(r.surcharge_eur_paid_GPU_hour*r.paid_gpu_hours_yr,r.incremental_finance_gap_eur_yr)
 r['cost_rank']=r.groupby(['policy','paid_occupancy']).net_power_cost_eur_MWh.rank(method='min').astype(int); return r

def main():
 ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--prices',required=True); ap.add_argument('--source',required=True,help='Identify actual data provider, not a scenario'); ap.add_argument('--out',default='OBSERVED_V9_12'); ar=ap.parse_args(); out=Path(ar.out); out.mkdir(exist_ok=True,parents=True)
 # Prevent stale outputs following failed reruns.
 for f in ['annual_capture_and_finance.csv','portfolio_rank_and_surcharge.csv','price_coverage.csv','provenance.json']:(out/f).unlink(missing_ok=True)
 (out/'STATUS.txt').write_text('NO_VALIDATED_RESULTS\n')
 p=pd.read_csv(ar.prices); audit,a=compute(p); audit.to_csv(out/'price_coverage.csv',index=False)
 if a.empty:raise SystemExit('No complete common UTC years. No finance ranking produced.')
 s=summarize(a); a.to_csv(out/'annual_capture_and_finance.csv',index=False); s.to_csv(out/'portfolio_rank_and_surcharge.csv',index=False)
 (out/'provenance.json').write_text(json.dumps({'source':ar.source,'input_file':Path(ar.prices).name,'input_sha256':hashlib.sha256(Path(ar.prices).read_bytes()).hexdigest(),'complete_years':sorted(map(int,a.year.unique())),'notes':'Historical nominal spot receipts; 7% and 0.641653 EUR/MWh assumptions held constant, fixed 114 EUR/MWh procurement. Export withholding after fixed physical dispatch; no intra-hour load forecast, battery reoptimization, or carbon replay.'},indent=2))
 (out/'STATUS.txt').write_text('VALIDATED_COMPLETE_YEAR_INPUT; SOURCE ACCURACY REQUIRES PROVENANCE REVIEW\n');print(s.query('paid_occupancy==0.9 and policy=="positive_only"')[['solar_MW','gross_capture_eur_MWh','net_power_cost_eur_MWh','cost_rank','surcharge_eur_paid_GPU_hour']].to_string(index=False))
if __name__=='__main__':main()
