"""Commercial add-on optimization; original free-food programme retained. All market/cost inputs scenarios.
Hourly thermal constraints at all ten sites, six-hour incremental storage. No sale, feed or carbon credits from unapproved pathways.
"""
from pathlib import Path
import json,numpy as np,pandas as pd
from scipy.optimize import linprog
import jiloca_circular_model as b
import run_v9_comparators as v
import v9_4_referee_economics as f
import cooling_hourly_resized as cool
from integrated_agriculture_v9_14 import heat_dispatch
R=Path(__file__).resolve().parent;O=R/'V9_16_RESULTS';O.mkdir(exist_ok=True)
# crop: gross kg/m2, sale fraction, producer €/kg, capex €/m2, other €/gross kg, FTE/ha, DLI, day/night C, ceiling ha
C=[('leafy_greens',28,.85,1.30,100,.43,3.5,14,18,14,20),('sweet_pepper',24,.85,1.15,110,.42,3.5,20,21,17,10),('strawberry',4.56,.90,2.19,65,.8,2.5,16,19,14,10),('raspberry',1.55,.90,7.50,65,1.5,2.5,16,19,13,10),('blueberry',4.5,.85,4.50,100,1.15,4,15,18,12,5),('seasonal_strawberry',4.56,.90,2.19,12,.60,1.5,16,19,12,10),('seasonal_raspberry',1.55,.90,7.50,12,1.50,1.8,16,19,12,10)]
# fish: gross kg/m2, sale fraction, producer €/kg, capex €/kg annual gross capacity, FCR, feed price, other €/gross kg, FTE/100t, temp, kWh/kg, ceiling ha
F=[('Atlantic_salmon',35,.90,7.,12,1.2,1.60,1.40,3,14,8,12),('whiteleg_prawn',12,.85,8.,475/12,1.6,1.65,1.15,7,30,22.5,8)]
def main():
 p=b.P;p['renewables'].update(wind_MW=200.,solar_MW=300.);s=b.input_sites();dt,w=b.weather_arrays(s);N=len(dt);sh=s.it_mw.to_numpy()/s.it_mw.sum();load,heat,ci=b.thermal_and_load(s,dt,w,False)
 months=dt.tz_convert('Europe/Madrid').month.to_numpy();hour=dt.tz_convert('Europe/Madrid').hour.to_numpy();dayid=pd.factorize(dt.tz_convert('Europe/Madrid').normalize())[0];night=(hour<8)|(hour>=18);eligible=((hour>=4)&(hour<8))|((hour>=18)&(hour<22));slots=np.bincount(dayid,weights=eligible.astype(float));names=[x[0] for x in C+F];n=len(names);H=np.zeros((len(s),N,n),np.float32);cold=H.copy();E=np.zeros((N,n));dl=[];chill=E.copy();le=np.zeros(n);lh=le.copy();ld=le.copy()
 for i,((temp,ghi,*_),row) in enumerate(zip(w,s.itertuples())):
  solarD=np.bincount(dayid,weights=ghi*3600*2*.65/1e6)
  for j,(name,y,sa,price,cap,var,fte,dli,td,tn,maxha) in enumerate(C):
   power=np.minimum(250,np.maximum(0,dli-solarD)/np.maximum(slots,1)/.0036)[dayid]*eligible/3;
   seasonal=name.startswith('seasonal_');active=np.isin(months,[5,6,7,8,9,10]) if seasonal else np.ones(N,dtype=bool);power*=0 if seasonal else 1;achieved=solarD+np.bincount(dayid,weights=power*3*.0036);dl.append(dict(site=row.site_id,product=name,target_day_fraction=float((achieved[np.bincount(dayid,weights=active.astype(float))>0]>=dli-1e-8).mean()),mean_DLI=float(achieved[np.bincount(dayid,weights=active.astype(float))>0].mean())))
   U=np.where(night,2.7,4.5);tset=np.where(night,tn,td);tset=np.where(active,tset,5.);before=np.maximum(0,U*np.maximum(0,tset-temp)-ghi*.2);useful=np.minimum(before,power*.75);H[i,:,j]=np.maximum(0,before-useful)*sh[i]*.01;cold[i,:,j]=np.maximum(0,U*np.maximum(0,tset-temp+3)-ghi*.2-power*.75)*sh[i]*.01;E[:,j]+=(power+12*1000/8766)*sh[i]*.01;le[j]+=power.sum()*sh[i]*.01/16;lh[j]+=useful.sum()*sh[i]*.01/16;ld[j]+=(power*(ghi<5)).sum()*sh[i]*.01/16
  for k,(name,y,sa,price,cap,fcr,fp,var,fte,tset,kwh,maxha) in enumerate(F):
   j=len(C)+k;base=5 if name=='Atlantic_salmon' else 19;H[i,:,j]=(base+1.5*np.maximum(0,tset-temp))*sh[i]*.01;cold[i,:,j]=(base+1.5*np.maximum(0,tset-temp+3))*sh[i]*.01;E[:,j]+=y*kwh*10/8766*sh[i]
   if name=='Atlantic_salmon':chill[:,j]+=(15+1.5*np.maximum(0,temp-tset))*sh[i]*.01/3 # isolated cold loop COP3 proxy; not validated
 # Food-grade smokehouse process heat and electricity per kg finished output; no heat savings credit.
 salj=names.index('Atlantic_salmon'); finished_per_ha=35*10000*.9*.5*.49
 for i in range(len(s)):
  H[i,:,salj]+=finished_per_ha*.5/8766/1000*sh[i];cold[i,:,salj]+=finished_per_ha*.5/8766/1000*sh[i]
 E[:,salj]+=finished_per_ha*1.5/8766/1000
 E+=chill;pd.DataFrame(dl).to_csv(O/'DLI_achievement.csv',index=False);avail=np.stack([ci[row.site_id]['recoverable_surplus_MW'] for row in s.itertuples()]);A=H.reshape(-1,n);B=avail.reshape(-1)
 # Relax to consecutive 24-h mean capacity, then replay site storage exactly and reduce area if needed.
 Ab=H.reshape(len(s),N//24,24,n).mean(axis=2).reshape(-1,n);Bb=avail.reshape(len(s),N//24,24).mean(axis=2).reshape(-1)
 caps=s.it_mw.to_numpy()*.84*.88*6
 def replay(x,hh=H):
  demanded=hh@x; used=np.zeros_like(demanded); gaps=np.zeros_like(demanded);source=np.zeros_like(demanded)
  for i in range(len(s)):
   zero=np.zeros(N);tt=heat_dispatch(zero,demanded[i],zero,avail[i],caps[i],.95,.001);used[i]=tt[1];gaps[i]=np.maximum(0,demanded[i]-tt[1]);source[i]=tt[3]
  return gaps,source
 def feasible_scale(x):
  if not np.any(x):return x
  if replay(x)[0].max()<1e-6:return x
  lo,hi=0.,1.
  for _ in range(24):
   mid=(lo+hi)/2
   if replay(x*mid)[0].max()<1e-6:lo=mid
   else:hi=mid
  return x*lo
 def solve(margin,bounds):
  idx=np.unique(np.r_[np.argmin(Bb),np.argmax(Ab,axis=0),np.arange(0,len(Bb),56)])
  for _ in range(60):
   q=linprog(-margin,A_ub=np.vstack([Ab[idx],np.ones(n)]),b_ub=np.r_[Bb[idx],60.],bounds=bounds,method='highs');assert q.success,q.message;err=Ab@q.x-Bb
   if err.max()<1e-6:return feasible_scale(q.x)
   idx=np.unique(np.r_[idx,np.argpartition(err,-30)[-30:]])
  raise RuntimeError('constraint generation failed')
 crf=b.annualize(.07,25);rows=[];summary=[];plans={};unitrows=[]
 for tech in ('discount_market','premium_channel','certification_price_scenario'):
  for pm in (1.,):
   units=[]
   for j,x in enumerate(C+F):
    if j<len(C):
     name,y,sa,price,cap,var,fte,*_,maxha=x
     if tech in ('efficient_conditional','paired_trial'):cap*=.60;fte*=.85
     feedkg=0.;gross=y*10000;costinputs=gross*var;jobs=fte;capital=cap*10000
    else:
     name,y,sa,price,cap,fcr,fp,var,fte,tset,kwh,maxha=x
     if tech in ('efficient_conditional','paired_trial'):cap*=.8;fte*=.8
     gross=y*10000;feedkg=gross*fcr;costinputs=gross*var+feedkg*fp;jobs=gross/100000*fte;capital=cap*gross
    sold=gross*sa
    if j<len(C): price*=1.10 if tech=='certification_price_scenario' else 1.
    if name=='whiteleg_prawn': price=12 if tech=='discount_market' else (18 if tech=='premium_channel' else 19.8)
    if name=='Atlantic_salmon':
     finished=sold*.5*.49; raw=7.; branded=20. if tech=='discount_market' else (25. if tech=='premium_channel' else 27.5);price=(sold*.5*raw+finished*branded)/sold
     costinputs+=finished*4.8;capital+=8000000/12
    nonpower=costinputs+sold*.35+jobs*35000+capital*(crf+.025);power=E[:,j].sum()/16;units.append(dict(product=name,gross_kg_ha=gross,saleable_kg_ha=sold,price_eur_kg=price*pm,capital_eur_ha=capital,feed_kg_ha=feedkg,nonpower_eur_ha=nonpower,power_MWh_ha=power,full_cost_eur_kg=(nonpower+power*114)/sold,margin_eur_ha=sold*price*pm-nonpower-power*114,FTE_ha=jobs,market_cap_ha=maxha))
   u=pd.DataFrame(units);u['technology']=tech;u['price_multiplier']=pm;unitrows.append(u);x=feasible_scale(np.r_[np.array([3.,0.,0.,0.,0.,0.,2.]),4.,2.]) if tech=='paired_trial' else solve(u.margin_eur_ha.to_numpy(),[(0,z) for z in u.market_cap_ha]);plans[(tech,pm)]=x;revenue=(x*u.saleable_kg_ha*u.price_eur_kg).sum();nonpower=(x*u.nonpower_eur_ha).sum();power=(x*u.power_MWh_ha).sum();jbs=(x*u.FTE_ha).sum();cg=replay(x,cold)[0];hg=replay(x)[0]
   for j,z in enumerate(x):rows.append(dict(technology=tech,price_multiplier=pm,product=names[j],area_ha=z,gross_t_yr=z*u.gross_kg_ha[j]/1000,saleable_t_yr=z*u.saleable_kg_ha[j]/1000,revenue_eur_yr=z*u.saleable_kg_ha[j]*u.price_eur_kg[j],nonpower_eur_yr=z*u.nonpower_eur_ha[j],electric_MWh_yr=z*u.power_MWh_ha[j],FTE=z*u.FTE_ha[j],feed_kg_yr=z*u.feed_kg_ha[j]))
   summary.append(dict(technology=tech,price_multiplier=pm,area_ha=x.sum(),gross_revenue_eur_yr=revenue,nonpower_eur_yr=nonpower,incremental_electric_MWh_yr=power,margin_at_114_eur_yr=revenue-nonpower-power*114,additional_FTE=jbs,heat_GWh_yr=(A@x).sum()/16000,historical_heat_gap_MWh_16yr=hg.sum(),cold_3K_addition_only_gap_MWh_16yr=cg.sum(),salmon_cooling_MWh_yr=(chill@x).sum()/16,LED_MWh_yr=le@x,LED_heat_offset_MWh_yr=lh@x,LED_dark_pct=100*(ld@x)/max(1,le@x)))
 U=pd.concat(unitrows);U.to_csv(O/'unit_economics.csv',index=False);Q=pd.DataFrame(rows);Q.to_csv(O/'optimized_product_ledger.csv',index=False);S=pd.DataFrame(summary);S.to_csv(O/'optimization_summary.csv',index=False)
 h=p['heat'];a=p['dryer_fertilizer'];water=h['alfalfa_wet_t_yr']*h['alfalfa_water_removed_fraction'];other=h['other_farm_water_removed_t_yr'];old=h['alfalfa_wet_t_yr']*a['alfalfa_discount_drying_eur_per_t_wet']+other*a['other_drying_fee_eur_per_t_water_evaporated'];D=[]
 for gas in (35,50.8,70):
  for discount in (.15,.175,.20):
   benchmark=20+(96.10-20)*gas/50.8;fee=benchmark*(1-discount);rev=water*fee+other*(20+(112-20)*gas/50.8)*(1-discount)
   for capex in (120,250,500):
    cost=(water+other)*capex*(crf+.025)+(water+other)*10;D.append(dict(gas_eur_MWh=gas,discount=discount,capital_eur_per_t_capacity=capex,gas_service_eur_t_evap=benchmark,fee_eur_t_evap=fee,alfalfa_fee_eur_t_wet=fee*h['alfalfa_water_removed_fraction'],external_water_t=water+other,old_receipts_eur=old,new_receipts_eur=rev,additional_unpriced_cost_eur=cost,delta_net_eur=rev-old-cost))
 D=pd.DataFrame(D);D.to_csv(O/'drying_price_sensitivity.csv',index=False);dry=float(D.query('gas_eur_MWh==50.8 and discount==.175 and capital_eur_per_t_capacity==250').iloc[0].delta_net_eur)
 flows=[]
 for (tech,pm),g in Q.groupby(['technology','price_multiplier']):
  sal=g.set_index('product').loc['Atlantic_salmon'];pr=g.set_index('product').loc['whiteleg_prawn'];plants=g.iloc[:len(C)].gross_t_yr.sum()*1000;sf=sal.feed_kg_yr;pf=pr.feed_kg_yr;sm=sal.gross_t_yr*1000*.10*.25;shrimp=pr.gross_t_yr*1000*.05*.25;plant=plants*.10*.10*.50
  for route,available,used in [('salmon_to_prawn',sm,min(sm,pf*.10)),('prawn_to_salmon',shrimp,min(shrimp,sf*.05)),('plant_trimmings_to_feed',plant,min(plant,(sf+pf)*.02))]:flows.append(dict(technology=tech,price_multiplier=pm,route=route,dry_ingredient_kg_available=available,dry_ingredient_kg_used=used,upper_bound_net_savings_eur=used*(1.6-.8),credited_savings_eur=0))
 pd.DataFrame(flows).to_csv(O/'cross_feed_mass_balance.csv',index=False)
 # Salt and water screening for separately isolated loops. No discharge or freshwater rights assumed.
 waterrows=[]
 for (tech,pm),g in Q.groupby(['technology','price_multiplier']):
  for name,salt in [('Atlantic_salmon',5),('whiteleg_prawn',25)]:
   gross=float(g.loc[g['product']==name,'gross_t_yr'].iloc[0])*1000
   for exchange in (.1,.3,.5):
    vol=gross*exchange;waterrows.append(dict(technology=tech,price_multiplier=pm,product=name,makeup_m3_per_kg_gross=exchange,salinity_kg_m3=salt,makeup_m3_yr=vol,upper_bound_salt_makeup_t_yr=vol*salt/1000))
 pd.DataFrame(waterrows).to_csv(O/'water_salt_screen.csv',index=False)
 basefin=pd.read_csv(R/'V9_11_RESULTS/portfolio_finance_base_summary.csv').set_index('solar_MW');feed=b.annual_feedstocks(s);mult=json.loads((R/'V9_RESULTS/V9_ASSUMPTIONS_AND_STATUS.json').read_text())['regional_proxy_speed_factor'];wind=v.wind_with_multiplier(s,w,mult);cool.CASES=[x for x in cool.CASES if x['id']=='expanded_55C_3C_Nminus1_quiet_night'];dispatch=[]
 for tech,pm in [('discount_market',1.),('premium_channel',1.),('certification_price_scenario',1.)]:
  x=plans[(tech,pm)];z=S[(S.technology==tech)&(S.price_multiplier==pm)].iloc[0];localheat=replay(x)[1];extra=E@x+localheat.sum(axis=0)*.015;ci2={row.site_id:{**ci[row.site_id],'residual_heat_MW':np.maximum(0,ci[row.site_id]['residual_heat_MW']-localheat[i]),'recoverable_surplus_MW':np.maximum(0,ci[row.site_id]['recoverable_surplus_MW']-localheat[i])} for i,row in enumerate(s.itertuples())}
  for mw in (300,):
   p['renewables']['solar_MW']=mw;pv,_=b.renewable_profiles(s,w);c,aux=cool.run_cooling(s,dt,w,ci2,pv_mwp=mw);d=b.network_dispatch(dt,load+extra+aux,pv,wind,feed);assert d.net_balance_error_MWh.abs().max()<1e-4;avg=d.mean(numeric_only=True);assets=f.pv_asset_cost({'wind':200*f.F['renewables_wind_CAPEX_eur_per_MW'],'solar_PV':mw*f.F['renewables_solar_CAPEX_eur_per_MW']},620*f.F['battery_CAPEX_eur_per_MWh'],.07)/f.apv(.07);cost=assets+avg.grid_import*114-avg.grid_export*(30*.93-.641653);old=basefin.loc[mw];delta=cost-old.net_power_cost_eur_MWh*old.local_load_MWh_yr;shared=5000000*(crf+.02)+caps.sum()*1000*30*(crf+.01) if x.sum()>1e-6 else 0;contrib=z.gross_revenue_eur_yr-z.nonpower_eur_yr-delta-shared;gap=old.incremental_finance_gap_eur_yr-contrib-dry;fibre_annual=15000000*(crf+.03)+.35*8766*114;payroll=254*35000*.5
   for occ in (.55,.7,.8,.9):dispatch.append(dict(technology=tech,price_multiplier=pm,solar_MW=mw,occupancy=occ,baseline_gap_eur_yr=old.incremental_finance_gap_eur_yr,incremental_power_cost_eur_yr=delta,additional_shared_loop_eur_yr=shared,commercial_net_contribution_eur_yr=contrib,drying_delta_net_eur_yr=dry,adjusted_gap_eur_yr=gap,surcharge_eur_GPU_h=gap/(34920*8760*occ),gap_with_fibre_and_half_unpriced_nonfarm_payroll_eur_yr=gap+fibre_annual+payroll,surcharge_with_fibre_and_half_unpriced_nonfarm_payroll=(gap+fibre_annual+payroll)/(34920*8760*occ),unserved_power_MWh=d.unserved_MWh.sum(),unserved_cooling_MWh=c.cooling_unserved_MWh_16yr.sum()))
   pd.DataFrame(dispatch).to_csv(O/'integrated_finance.csv',index=False);print('dispatch',tech,pm,mw,flush=True)

 # Product split preserves raw opportunity cost; no double-counted raw fish or residue receipts.
 split=[]
 for case,g in Q.groupby('technology'):
  sal=g[g['product'].eq('Atlantic_salmon')].iloc[0];pr=g[g['product'].eq('whiteleg_prawn')].iloc[0];pbr=20 if case=='discount_market' else 25 if case=='premium_channel' else 27.5
  t=sal.saleable_t_yr;inp=t*.5;fin=inp*.49;raw=t-inp;assert abs((raw*7+fin*pbr)*1000-sal.revenue_eur_yr)<.001
  split.append(dict(case=case,whole_salmon_available_t=t,whole_sold_t=raw,processing_input_t=inp,finished_product_t=fin,processing_residue_t=inp-fin,raw_price_eur_kg=7,branded_price_eur_kg=pbr,branded_receipts_eur=fin*pbr*1000,whole_receipts_eur=raw*7000,prawn_saleable_t=pr.saleable_t_yr,prawn_receipts_eur=pr.revenue_eur_yr,processing_electric_MWh=fin*1.5,processing_heat_MWh=fin*.5,byproduct_revenue_credited_eur=0))
 pd.DataFrame(split).to_csv(O/'processing_product_breakdown.csv',index=False)
 assert S.historical_heat_gap_MWh_16yr.max()<1e-3;print(S.to_string(index=False),flush=True)
if __name__=='__main__':main()
