"""Download Spanish day-ahead prices from Energy-Charts (public, no token), or
normalize the OMIE-derived archive at native resolution. Reject incomplete years.
The original market operator is OMIE; cite the retrieval route and source of record.
"""
from pathlib import Path
import argparse,hashlib,json,time
import numpy as np,pandas as pd,requests
from price_capture_v9_12 import intervals
BOUNDARY=pd.Timestamp('2025-10-01',tz='Europe/Madrid').tz_convert('UTC')
API='https://api.energy-charts.info/price'
HF='https://huggingface.co/datasets/hsilvosa/omie-electricity/resolve/main/data'
def native_omie(d):
 out=[];d=d.copy();d['date']=pd.to_datetime(d.date).dt.normalize();d['hour']=pd.to_numeric(d.hour,errors='raise');d['price_es']=pd.to_numeric(d.price_es,errors='raise')
 for day,g in d.groupby('date',sort=True):
  a=day.tz_localize('Europe/Madrid').tz_convert('UTC');b=(day+pd.Timedelta(days=1)).tz_localize('Europe/Madrid').tz_convert('UTC');m=15 if a>=BOUNDARY else 60
  t=pd.date_range(a,b,freq=f'{m}min',inclusive='left');g=g.sort_values('hour');assert np.array_equal(g.hour.to_numpy(),np.arange(1,len(t)+1)),f'Bad period sequence {day}'
  out.append(pd.DataFrame({'timestamp_utc':t,'price_eur_per_MWh':g.price_es.to_numpy(),'duration_minutes':m}))
 return pd.concat(out,ignore_index=True)
def complete(p,y):
 a=pd.Timestamp(f'{y}-01-01',tz='UTC');b=pd.Timestamp(f'{y+1}-01-01',tz='UTC');p=p[(p.timestamp_utc>=a)&(p.timestamp_utc<b)].copy();h=intervals(p);expected=pd.date_range(a,b,freq='h',inclusive='left');assert h.index.equals(expected),f'Incomplete UTC year {y}';return p

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--route',choices=['energy-charts','omie-mirror'],default='energy-charts');ap.add_argument('--start',type=int,default=2015);ap.add_argument('--end',type=int,default=2025);ap.add_argument('--out',default='observed_es_prices.csv');ap.add_argument('--cache',default='PRICE_SOURCE_RAW');a=ap.parse_args();cache=Path(a.cache);cache.mkdir(exist_ok=True,parents=True);out=Path(a.out);out.unlink(missing_ok=True);parts=[];audit=[];prov=[]
 session=requests.Session();session.headers['User-Agent']='Jiloca academic electricity market research/9.12'
 def fetch(url,f,params=None):
  if not f.exists():
   r=session.get(url,params=params,timeout=(10,90));r.raise_for_status();f.write_bytes(r.content)
  prov.append({'url':url,'params':params,'file':f.name,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()});return f
 if a.route=='energy-charts':
  for y in range(a.start,a.end+1):
   try:
    # Use UTC bounds and include final delivery interval; discard outside year.
    start=pd.Timestamp(f'{y}-01-01',tz='UTC');end=pd.Timestamp(f'{y+1}-01-01',tz='UTC');params={'bzn':'ES','start':int(start.timestamp()),'end':int((end-pd.Timedelta(seconds=1)).timestamp())}
    f=fetch(API,cache/f'energy_charts_es_{y}.json',params);d=json.loads(f.read_text());t=pd.to_datetime(d['unix_seconds'],unit='s',utc=True);p=pd.DataFrame({'timestamp_utc':t,'price_eur_per_MWh':d['price'],'duration_minutes':np.where(t>=BOUNDARY,15,60)});p=complete(p,y);parts.append(p);audit.append([y,'complete',len(p)])
   except Exception as e:audit.append([y,f'{type(e).__name__}: {e}',0]);print(y,'unavailable',str(e),flush=True)
   time.sleep(1)
 else:
  # Include the following local-year file so UTC December 31 is complete.
  frames=[]
  for y in range(max(a.start,2023),min(a.end+1,2026)+1):
   try:
    f=cache/f'omie_marginal_prices_{y}.parquet';fetch(f'{HF}/{f.name}',f);frames.append(pd.read_parquet(f))
   except Exception as e: print(y,'mirror unavailable',str(e),flush=True)
  if frames:
   p=native_omie(pd.concat(frames,ignore_index=True))
   for y in range(max(a.start,2023),min(a.end,2025)+1):
    try:q=complete(p,y);parts.append(q);audit.append([y,'complete',len(q)])
    except Exception as e:audit.append([y,str(e),0])
 pd.DataFrame(audit,columns=['year','status','native_periods']).to_csv(cache/'coverage.csv',index=False);(cache/'provenance.json').write_text(json.dumps({'route':a.route,'source_of_record':'OMIE / ENTSO-E Transparency Platform, Spanish bidding zone ES','retrieved_files':prov},indent=2))
 if not parts:raise SystemExit('No complete observed UTC years retrieved; no price input written.')
 pd.concat(parts,ignore_index=True).to_csv(out,index=False);print('Complete market years:',[r[0] for r in audit if r[1]=='complete'])
if __name__=='__main__':main()
