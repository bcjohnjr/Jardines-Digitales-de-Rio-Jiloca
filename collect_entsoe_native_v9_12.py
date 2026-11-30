"""Authenticated ENTSO-E day-ahead prices, native Spanish settlement periods."""
import argparse,os,time,json,hashlib
from pathlib import Path
import numpy as np,pandas as pd
from entsoe import EntsoePandasClient
from collect_public_prices_v9_12 import complete,BOUNDARY

def main():
 p=argparse.ArgumentParser();p.add_argument('--start',type=int,default=2015);p.add_argument('--end',type=int,default=2025);p.add_argument('--out',default='observed_es_prices.csv');a=p.parse_args();out=Path(a.out);out.unlink(missing_ok=True);client=EntsoePandasClient(api_key=os.environ['ENTSOE_API_TOKEN']);parts=[];audit=[];cache=Path('ENTSOE_NATIVE_RAW');cache.mkdir(exist_ok=True);prov=[]
 for y in range(a.start,a.end+1):
  try:
   start=pd.Timestamp(f'{y}-01-01',tz='UTC');end=pd.Timestamp(f'{y+1}-01-01',tz='UTC');s=client.query_day_ahead_prices('ES',start=start,end=end).tz_convert('UTC').sort_index();t=s.index;d=pd.DataFrame({'timestamp_utc':t,'price_eur_per_MWh':s.to_numpy(),'duration_minutes':np.where(t>=BOUNDARY,15,60)});d=complete(d,y);f=cache/f'ES_A44_{y}.csv';d.to_csv(f,index=False);prov.append({'year':y,'file':f.name,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()});parts.append(d);audit.append([y,'complete',len(d)])
  except Exception as e:audit.append([y,type(e).__name__,0]);print(y,type(e).__name__,flush=True)
  time.sleep(1)
 pd.DataFrame(audit,columns=['year','status','native_periods']).to_csv(cache/'coverage.csv',index=False);(cache/'provenance.json').write_text(json.dumps({'source':'ENTSO-E Transparency Platform A44 ES; native intervals','files':prov},indent=2))
 if not parts:raise SystemExit('No complete observed UTC years retrieved.')
 pd.concat(parts,ignore_index=True).to_csv(out,index=False)
if __name__=='__main__':main()
