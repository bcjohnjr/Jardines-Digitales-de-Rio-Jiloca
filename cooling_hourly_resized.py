"""Vectorised weather heat sinks plus chronological storage state. Screen only.
This module is imported into jiloca_circular_model.py to account for fan/pump electricity.
Not certified by hardware vendors. No evaporative river cooling or water discharge.
"""
from __future__ import annotations
import csv,math
import numpy as np
import pandas as pd
SIGMA=5.670374419e-8
CASES=[
 dict(id='reference_dedicated_cooler',firm=True,temperature=45,dryer_ratio=0,pvt_frac=0,store_hours=0,active_frac=0,air_delta=0,bank=1,night_fans=True),
 dict(id='existing_45C',firm=False,temperature=45,dryer_ratio=.70,pvt_frac=.25,store_hours=4,active_frac=.25,air_delta=0,bank=1,night_fans=True),
 dict(id='expanded_55C',firm=False,temperature=55,dryer_ratio=1.5,pvt_frac=.40,store_hours=8,active_frac=.75,air_delta=0,bank=1,night_fans=True),
 dict(id='expanded_55C_3C_Nminus1',firm=False,temperature=55,dryer_ratio=1.5,pvt_frac=.40,store_hours=8,active_frac=.75,air_delta=3,bank=.75,night_fans=True),
 dict(id='expanded_55C_3C_Nminus1_quiet_night',firm=False,temperature=55,dryer_ratio=3.2,pvt_frac=1.0,store_hours=24,active_frac=.75,air_delta=3,bank=.75,night_fans=False)
]

def pvt_flux(tair,wind10,dew,cloud,tfluid):
 dew=np.clip(dew,-40,35)
 epsclear=np.clip(.711+.0056*dew+.000073*dew**2,.65,.92)
 cloud=np.clip(cloud/100,0,1)
 epssky=np.minimum(1,epsclear+(1-epsclear)*cloud**2)
 sky=(tair+273.15)*epssky**.25-273.15
 hconv=5+3*np.maximum(0,wind10)
 hr=4*.90*SIGMA*((tair+tfluid)*.5+273.15)**3
 htotal=hconv+hr
 sink=(hconv*tair+hr*sky)/htotal
 ueq=15*htotal/(15+htotal)
 return np.maximum(0,ueq*(tfluid-sink))

def run_cooling(sites,dates,weather,cool_inputs,pv_mwp=220):
 n=len(dates);total_it=float(sites.it_mw.sum());year=dates.year.to_numpy();hour=dates.tz_convert('Europe/Madrid').hour.to_numpy()
 records=[];aux_selected=np.zeros(n);annual=[]
 for cc in CASES:
  cc_aux=np.zeros(n)
  for site,w in zip(sites.itertuples(),weather):
   ta,ghi,_,v10,dew,cloud=w; ci=cool_inputs[site.site_id]
   heat=ci['residual_heat_MW'].copy()
   # 3 C heatwave stress: reduce useful IT heat offtake by 10% of nominal IT.
   # This also represents a conservative loss of coincident thermal sinks.
   if cc['air_delta']>0:heat=np.minimum(site.it_mw*1.05,heat+site.it_mw*.10)
   # 45C at rack inlet, about 55C at rack return at OEM 177 L/min flow per rack.
   # 55C case denotes RACK RETURN fluid, NOT the rack inlet or a raised high-side loop.
   # The data centre uses no heat pumps; a 3 K secondary heat-exchanger approach
   # is assumed for PVT and empty-dryer sink calculations (screening only).
   sink_temperature_C=cc['temperature']-(3.0 if cc['temperature']>=55 else 0.0)
   this_air=ta+cc['air_delta'];this_dew=dew+cc['air_delta']
   if cc['firm']:
    rejected=heat;short=np.zeros(n);pv_out=np.zeros(n);dryer_out=np.zeros(n)
    store_cap=0.;store=np.zeros(n);aux=heat*.018
   else:
    pv_area=(pv_mwp*1e6/220)*(site.it_mw/total_it)*cc['pvt_frac']
    pvt_mw=np.where(ghi<5,np.minimum(site.it_mw*1.05,pvt_flux(this_air,v10,this_dew,cloud,sink_temperature_C)*pv_area/1e6),0.0)
    cooler_design=site.it_mw*1.05*cc['dryer_ratio']
    elev=np.clip(sink_temperature_C-5-this_air,0,15)/15
    availability=np.where(ci['drying_active'],cc['active_frac'],1)*cc['bank']
    if not cc['night_fans']:availability=np.where((hour>=22)|(hour<7),0.0,availability)
    dryer_mw=cooler_design*elev*availability
    short=np.zeros(n);pv_out=np.zeros(n);dryer_out=np.zeros(n)
    store_cap=site.it_mw*1.05*cc['store_hours']; soc=store_cap*.5
    store=np.zeros(n)
    aux=np.zeros(n)
    maxcharge=store_cap*.25;maxdischarge=store_cap*.25
    # Chronological storage and cooling dispatch; pure Python scalar loop, but no timestamp parsing.
    for i in range(n):
     need=float(heat[i]);pc=float(pvt_mw[i]);dc=float(dryer_mw[i])
     p=min(need,pc);need-=p
     d=min(need,dc);need-=d
     charge=min(need,maxcharge,max(0,store_cap-soc))
     soc+=charge;need-=charge
     take=min(soc,maxdischarge,max(0,pc-p)+max(0,dc-d))
     soc-=take
     soc*= (1-0.005/24) # thermal store passive loss, 0.5% per day screen
     to_p=min(take,max(0,pc-p));p+=to_p;d+=take-to_p
     pv_out[i]=p;dryer_out[i]=d;short[i]=need;store[i]=soc
     aux[i]=p*.010+d*.023 # liquid-loop pump and air-fan proxy; NO heat pump
   cc_aux+=aux
   # Case annual load for electricity included only on the chosen stressed quiet-hours design.
   dry_air=site.it_mw*1.05*cc['dryer_ratio']*1e6/(1.2*1005*15)*3600
   pv_area=(pv_mwp*1e6/220)*(site.it_mw/total_it)*cc['pvt_frac']
   cost=(site.it_mw*1.05*cc['dryer_ratio']*1000*115+pv_area*12+store_cap*1000*18+75000) if not cc['firm'] else site.it_mw*1.05*1000*1.15*180
   records.append({'case':cc['id'],'site_id':site.site_id,'population':site.population_working_estimate,'it_mw':site.it_mw,
       'thermal_IT_load_MWh_16yr':site.it_mw*1.05*n,'residual_after_real_thermal_use_MWh_16yr':float(heat.sum()),
       'empty_dryer_rejected_MWh_16yr':float(dryer_out.sum()),'PVT_rejected_MWh_16yr':float(pv_out.sum()),
       'cooling_unserved_MWh_16yr':float(short.sum()),'cooling_unserved_hours_16yr':int(np.count_nonzero(short>1e-8)),
       'peak_unserved_MW':float(short.max()),'cooling_fan_and_PVT_pump_MWh_16yr':float(aux.sum()),
       'dryer_exhaust_airflow_m3_h_nameplate':dry_air,'PVT_area_m2':pv_area,'storage_MWh':store_cap,
       'conditional_CAPEX_eur':cost,'status':'UNVERIFIED_VENDOR_SCREEN; 45C GPU_INLET, ~55C RACK_RETURN, 3K HX_APPROACH; NO_HEAT_PUMP'})
  if cc['id']=='expanded_55C_3C_Nminus1_quiet_night': aux_selected=cc_aux
  for yy in range(2010,2026):
   # Cooling power individual site/year results are already retained in records as 16-year totals.
   pass
 return pd.DataFrame(records),aux_selected
