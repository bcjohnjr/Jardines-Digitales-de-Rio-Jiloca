"""Dedicated fibre geometry and cross-site training communication screen.
No benchmark, route survey, contract, product performance guarantee or training convergence claim.
"""
from pathlib import Path
import math, numpy as np,pandas as pd
R=Path(__file__).resolve().parent; O=R/'V9_14_RESULTS';O.mkdir(exist_ok=True)
s=pd.read_csv(R/'sites.csv').query('role=="jiloca_site"').sort_values('latitude').reset_index(drop=True)
def km(a,b):
 la1,la2=map(math.radians,[a.latitude,b.latitude]); dlo=math.radians(b.longitude-a.longitude);dla=la2-la1
 return 6371*2*math.asin(math.sqrt(math.sin(dla/2)**2+math.cos(la1)*math.cos(la2)*math.sin(dlo/2)**2))
links=[]
for i in range(len(s)):
 a,b=s.iloc[i],s.iloc[(i+1)%len(s)]; d=km(a,b);links.append(dict(source=a.site_id,destination=b.site_id,geodesic_km=d,route_screen_km=d*1.3,propagation_one_way_us=d*1.3*5))
l=pd.DataFrame(links);l.to_csv(O/'fibre_ring_geometry.csv',index=False)
# Every ring edge carries every site-reduced gradient shard. B is aggregate *per direction* bottleneck, not sum of ports network-wide.
# Full duplex provisioned ring, no oversubscription beyond stated utilization. A second diverse path is necessary; degraded link is half bandwidth sensitivity, not physical proof.
rows=[];n=len(s); tau=(l.route_screen_km.max()*5+25)*1e-6 # 25 us processing allowance per phase, no queue guarantee
for model in (70,100,400,1000):
 for bps in (.8,3.2,6.4,12.8):
  for health in (1.,.5):
   for bytesper in (2.,.5):
    for comp in (1.,5.,20.):
     for sync in (1,32,128):
      payload=model*1e9*bytesper; effective=bps*1e12/8*.75*health; sync_s=2*(n-1)/n*payload/effective+2*(n-1)*tau; penalty=sync_s/sync; efficiency=comp/(comp+penalty)
      rows.append(dict(parameters_billion=model,raw_bottleneck_Tbps=bps,healthy_capacity_fraction=health,link_efficiency=.75,bytes_per_parameter=bytesper,compute_seconds_per_step=comp,local_steps_per_sync=sync,gradient_payload_GB=payload/1e9,ring_sync_seconds=sync_s,amortized_comm_seconds_per_step=penalty,compute_only_fraction=efficiency,elapsed_time_multiplier=1/efficiency,required_raw_Tbps_for_90pct_eff=(2*(n-1)/n*payload*8/((comp*sync/9-2*(n-1)*tau)*.75*health)/1e12 if comp*sync/9>2*(n-1)*tau else np.inf),effective_work_hour_price_eur_at_base_6_and_surcharge_0_30=6.30/efficiency))
a=pd.DataFrame(rows);a.to_csv(O/'training_communication_sensitivity.csv',index=False)
assert (a.compute_only_fraction>0).all() and (a.compute_only_fraction<=1).all();assert (a.ring_sync_seconds>0).all()
# Unequal sites: assign tokens proportional to local measured throughput; same model replica memory per site, not same GPU count.
s['racks']=np.ceil(s.it_mw*1000/135).astype(int);s['GPUs']=s.racks*72;s['token_share']=s.GPUs/s.GPUs.sum();s['HBM_TB_at_279GB_GPU']=s.GPUs*279/1000;s['optimizer_state_TB_1T_at_16B_param']=16.;s['min_GPUs_1T_state_at_70pct_usable_HBM']=math.ceil(16e12/(279e9*.7));s[['site_id','racks','GPUs','token_share','HBM_TB_at_279GB_GPU','optimizer_state_TB_1T_at_16B_param','min_GPUs_1T_state_at_70pct_usable_HBM']].to_csv(O/'site_training_allocation.csv',index=False)
assert s.GPUs.sum()==34920
print(l.to_string(index=False));print(a.query('parameters_billion==400 and raw_bottleneck_Tbps==6.4 and healthy_capacity_fraction==1 and bytes_per_parameter==2 and compute_seconds_per_step==5 and local_steps_per_sync in [1,32]').to_string(index=False));print('PASS: geometry, 576 communication scenarios, GPU slots and token shares')
