"""Synthetic unit tests only; never writes or represents real prices."""
import numpy as np,pandas as pd
import price_capture_v9_12 as q
from collect_public_prices_v9_12 import native_omie,complete

def main():
 t=pd.date_range('2024-01-01','2025-01-01',freq='h',inclusive='left',tz='UTC'); p=pd.DataFrame({'timestamp_utc':t,'price_eur_per_MWh':30.}); audit,a=q.compute(p); s=q.summarize(a); assert audit.query('complete').year.tolist()==[2024] and len(a)==20 and len(s)==140
 assert np.allclose(a.query('policy=="positive_only"').net_power_cost_eur_MWh,a.query('policy=="flat_30_matched"').net_power_cost_eur_MWh)
 assert np.allclose(a.query('policy=="positive_only"').total_extra_curtailment_MWh,0)
 assert np.allclose(a.query('policy=="positive_only"').unrestricted_capture_eur_MWh,30)
 audit2,a2=q.compute(p.iloc[:-1]);assert a2.empty and not audit2.complete.any()
 z=pd.DataFrame({'timestamp_utc':pd.date_range('2025-10-01',periods=4,freq='15min',tz='UTC'),'price_eur_per_MWh':[20,0,-10,.2],'duration_minutes':15});h=q.intervals(z).iloc[0];assert h.positive_w==.5 and h.zero_w==.25 and h.negative_w==.25 and h.net_opt_w==.25 and np.isclose(h.gross,2.55)
 for bad in (z.iloc[:3],pd.concat([z,z.iloc[:1]],ignore_index=True)):
  try:q.intervals(bad)
  except (AssertionError,ValueError):pass
  else:raise AssertionError('Malformed interval input accepted')
 # DST local day lengths before and after the market time unit transition.
 for day,count in [('2024-03-31',23),('2024-10-27',25),('2025-10-26',100)]:
  raw=pd.DataFrame({'date':[day]*count,'hour':range(1,count+1),'price_es':[30]*count});n=native_omie(raw);assert len(n)==count and n.timestamp_utc.is_unique;assert len(q.intervals(n))==count/(4 if count==100 else 1)
 print('PASS: 5 portfolios, 4 policies, 7 occupancies; €30 identity; missing year; native quarter-hour signs; duplicate/missing interval rejection; 23/25-hour and 100-quarter-hour DST days.')
if __name__=='__main__':main()
