"""Import ENTSO-E day-ahead Spanish prices; no imputation; timezone-safe 15-minute aggregation.
Requires pip install entsoe-py and ENTSOE_API_TOKEN environment variable.
"""
import argparse, os, time
from pathlib import Path
import pandas as pd
from entsoe import EntsoePandasClient
p=argparse.ArgumentParser(); p.add_argument('--start',type=int,default=2015);p.add_argument('--end',type=int,default=2025);p.add_argument('--out',default='entsoe_es_prices.csv'); a=p.parse_args()
client=EntsoePandasClient(api_key=os.environ['ENTSOE_API_TOKEN']); parts=[]; audit=[]
for y in range(a.start,a.end+1):
 try:
  start=pd.Timestamp(f'{y}-01-01',tz='UTC'); end=pd.Timestamp(f'{y+1}-01-01',tz='UTC'); s=client.query_day_ahead_prices('ES',start=start,end=end).tz_convert('UTC').sort_index(); s=s[(s.index>=start)&(s.index<end)]
  if s.index.has_duplicates: raise ValueError('duplicate delivery interval')
  # expand each quote only across its actual interval, with explicit gap protection; post 2025-10-01 day-ahead transition at local midnight.
  boundary=pd.Timestamp('2025-10-01',tz='Europe/Madrid').tz_convert('UTC'); before=s[s.index<boundary]; after=s[s.index>=boundary]
  if len(before) and any(before.index.minute!=0): raise ValueError('unexpected pre-transition granularity')
  if len(after):
   if any(after.index.minute%15!=0): raise ValueError('unexpected quarter-hour offset')
   counts=after.resample('h').count(); after=after.resample('h').mean().where(counts==4)
  hourly=pd.concat([before,after]).sort_index().reindex(pd.date_range(start,end,freq='h',inclusive='left'))
  if not hourly.notna().all(): raise ValueError(f'{hourly.isna().sum()} missing hours')
  parts.append(hourly); audit.append((y,len(hourly),int((hourly<=0).sum()),'complete'))
 except Exception as e: audit.append((y,0,0,str(e))); print(y,e)
 time.sleep(1)
pd.DataFrame(audit,columns=['year','hours','nonpositive_hours','status']).to_csv('entsoe_es_coverage.csv',index=False)
if not parts: raise SystemExit('No complete observed years; no price input generated')
pd.concat(parts).rename('price_eur_per_MWh').rename_axis('timestamp_utc').to_csv(a.out)
