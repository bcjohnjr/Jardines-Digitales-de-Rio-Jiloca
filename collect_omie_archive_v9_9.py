"""Optional token-free import of public OMIE-derived marginal-price archive (2023–2026).
Source: https://huggingface.co/datasets/hsilvosa/omie-electricity (corrected release 2026-10-11 or later).
Original source: OMIE marginalpdbc. This is a third-party standardized mirror, not a direct OMIE download.
Use local-market delivery periods and elapsed UTC hours; reject missing/duplicate periods and partial hours.
"""
from pathlib import Path
import argparse, hashlib, json
import pandas as pd, numpy as np
import requests
BASE='https://huggingface.co/datasets/hsilvosa/omie-electricity/resolve/main/data'
TZ='Europe/Madrid'

def normalize(d):
 required={'date','hour','price_es'}
 if not required<=set(d.columns): raise ValueError(f'Missing columns: {required-set(d.columns)}')
 d=d.copy();d['date']=pd.to_datetime(d.date).dt.normalize();d['hour']=pd.to_numeric(d.hour,errors='raise');d['price_es']=pd.to_numeric(d.price_es,errors='raise')
 if not np.isfinite(d.price_es).all() or not (d.hour%1==0).all():raise ValueError('Invalid period or price')
 out=[];audit=[]
 for day,g in d.groupby('date',sort=True):
  start=day.tz_localize(TZ).tz_convert('UTC');end=(day+pd.Timedelta(days=1)).tz_localize(TZ).tz_convert('UTC');step=15 if day>=pd.Timestamp('2025-10-01') else 60
  times=pd.date_range(start,end,freq=f'{step}min',inclusive='left');g=g.sort_values('hour');expected=np.arange(1,len(times)+1)
  if len(g)!=len(times) or not np.array_equal(g.hour.to_numpy(),expected):raise ValueError(f'Incomplete or duplicate local-day periods for {day.date()}: got {len(g)}, expected {len(times)}')
  out.append(pd.DataFrame({'timestamp_utc':times,'price_eur_per_MWh':g.price_es.to_numpy(),'duration_minutes':step}))
  audit.append({'delivery_date':str(day.date()),'period_minutes':step,'period_count':len(times)})
 if not out:raise ValueError('No rows')
 p=pd.concat(out,ignore_index=True);assert not p.timestamp_utc.duplicated().any();p['utc_hour']=p.timestamp_utc.dt.floor('h');p['weighted']=p.price_eur_per_MWh*p.duration_minutes
 h=p.groupby('utc_hour',as_index=False).agg(weighted=('weighted','sum'),minutes=('duration_minutes','sum'))
 if not h.minutes.eq(60).all():raise ValueError('Incomplete or overlapping UTC hour')
 h['price_eur_per_MWh']=h.weighted/h.minutes;return h.rename(columns={'utc_hour':'timestamp_utc'})[['timestamp_utc','price_eur_per_MWh']],pd.DataFrame(audit)

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--cache',default='OMIE_ARCHIVE_RAW');p.add_argument('--out',default='omie_archive_es_prices.csv');p.add_argument('--local-only',action='store_true');a=p.parse_args();cache=Path(a.cache);cache.mkdir(exist_ok=True,parents=True);frames=[];prov=[]
 for y in range(2023,2027):
  f=cache/f'omie_marginal_prices_{y}.parquet';url=f'{BASE}/{f.name}'
  if not f.exists():
   if a.local_only:raise FileNotFoundError(f)
   res=requests.get(url,timeout=90);res.raise_for_status();f.write_bytes(res.content)
  df=pd.read_parquet(f);frames.append(df);prov.append({'year_file':y,'url':url,'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'rows':len(df)})
 h,audit=normalize(pd.concat(frames,ignore_index=True));h.to_csv(a.out,index=False);audit.to_csv(cache/'delivery_day_audit.csv',index=False);(cache/'provenance.json').write_text(json.dumps(prov,indent=2));print('Normalized UTC hours:',len(h),'; price capture uses complete UTC years only')
if __name__=='__main__':main()
