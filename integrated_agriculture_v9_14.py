"""Independent expansion screen, retaining the validated community-only reference.
Run from any directory. Requires existing weather, model and numpy/pandas/numba.
All yields, prices and costs are scenario assumptions, not operating measurements.
"""
from pathlib import Path
import json, math, argparse, numpy as np, pandas as pd
from numba import njit
import jiloca_circular_model as b
import run_v9_comparators as v
import v9_4_referee_economics as f
import cooling_hourly_resized as cool
R=Path(__file__).resolve().parent; O=R/'V9_14_RESULTS'; O.mkdir(exist_ok=True)
# Area shares of greenhouse. Annual gross kg/m2; price at farm gate/packed sale (scenario),
# non-labour cost per gross kg; installed capital €/m2 (including enclosure/LED);
# FTE/ha; target DLI mol/m2/day; heat setpoint day/night; operating months.
CROPS=[('sweet_pepper',.32,24,1.15,.42,110,3.5,20,21,17,tuple(range(1,13))),
('leafy_greens',.20,28,1.30,.43,100,3.5,14,18,14,tuple(range(1,13))),
('strawberry',.15,10,3.0,.90,125,5,16,19,14,tuple(range(1,13))),
('raspberry',.13,5.5,6.0,1.50,115,5,16,19,13,tuple(range(1,13))),
('blueberry',.12,4.5,4.5,1.15,100,4,15,18,12,tuple(range(1,13))),
('citrus',.04,4,0.65,.25,70,2,12,16,8,tuple(range(1,13))),
('watermelon',.04,12,.55,.24,75,2.5,18,23,17,tuple(range(4,11)))]
# RAS facility footprint, not tank surface. Gross harvest kg/m2/yr; saleable fraction;
# price; feed FCR; feed €/kg; non-feed variable €/gross kg; capex €/m2; FTE/100 t; water target C; electricity kWh/kg.
FISH=[('whiteleg_prawn',.45,12,.85,8.0,1.6,1.65,1.15,475,7,30,22.5),('Nile_tilapia',.55,18,.85,3.6,1.5,1.1,.65,475,6,28,15)]
PRICE_LEVELS={'downside':.75,'base':1.,'premium':1.35,'high_price_stress':2.0}; OCC=(.55,.7,.8,.9)
# Explicit model parameters, readily editable; price multiplier is a sales sensitivity, not certification WTP evidence.
SETTINGS=dict(day_U_W_m2K=4.5,night_U_W_m2K=2.7,greenhouse_solar_heat_fraction=.20,PAR_umol_J=2.,canopy_solar_transmission=.65,LED_umol_J=3.,LED_max_umol_m2_s=250.,LED_heat_retention=.75,LED_dark_window_local='04:00–08:00 and 18:00–22:00; 83% in modeled dark hours',thermal_storage_hours=6,thermal_storage_efficiency_each=.95,thermal_storage_loss_hour=.001,thermal_storage_cost_eur_kWh=30,thermal_storage_OM_fraction=.01,thermal_distribution_aux_fraction=.015,greenhouse_aux_kWh_m2_yr=12,ras_base_W_m2=19,ras_temp_W_m2K=1.5,discount_rate=.07,loaded_FTE_eur_yr=35000,facility_OM_fraction=.025,packing_distribution_eur_kg=.16,fibre_extra_power_MW=.35,fibre_capex_eur=15000000,fibre_OM_fraction=.03,thermal_loop_capex_eur=5000000,thermal_loop_OM_fraction=.02,baseline_nonfarm_FTE=424,local_hiring_fraction=.8,grid_import_eur_MWh=114,export_eur_MWh=30,food_loss=.15)
# Thermal storage tracks useful heat downstream of network. No credit for LED heat in GPU ledger.
@njit
def heat_dispatch(fixed,gh,fish,avail,cap,eta,loss):
 n=len(gh); out=np.zeros((8,n)); soc=0.
 for i in range(n):
  soc*=1-loss; a=avail[i]; demand=fixed[i]+gh[i]+fish[i]
  direct=min(a,demand); a-=direct; left=demand-direct
  dis=min(left,soc*eta); soc-=dis/eta
  delivered=direct+dis; remain=delivered
  # Protect existing services, then aquatic animals, then greenhouse.
  fx=min(fixed[i],remain);remain-=fx; fi=min(fish[i],remain);remain-=fi; g=min(gh[i],remain)
  ch=min(a,(cap-soc)/eta);soc+=ch*eta
  out[0,i]=fx;out[1,i]=g;out[2,i]=fi;out[3,i]=direct+ch;out[4,i]=soc;out[5,i]=a-ch;out[6,i]=dis;out[7,i]=ch
 return out

def main():
 global O
 ap=argparse.ArgumentParser();ap.add_argument('--emergency',action='store_true');ap.add_argument('--case',choices=['heat_max','balanced','starter','extended_storage'],default='heat_max');args=ap.parse_args()
 if args.case!='heat_max':O=R/'V9_14_RESULTS'/args.case;O.mkdir(parents=True,exist_ok=True)
 p=b.P; p['renewables'].update(wind_MW=200.,solar_MW=660.);s=b.input_sites();dt,w=b.weather_arrays(s);N=len(dt); yrs=dt.year.to_numpy(); months=dt.month.to_numpy(); local=dt.tz_convert('Europe/Madrid'); hour=local.hour.to_numpy(); dayid=pd.factorize(local.normalize())[0]; night=(hour<8)|(hour>=18); eligible=(hour>=4)&(hour<8)|(hour>=18)&(hour<22); slot=(dt.dayofweek.to_numpy()<6)&(dt.hour.to_numpy()>=8)&(dt.hour.to_numpy()<18)
 h=p['heat']; r=p['renewables']; feed=b.annual_feedstocks(s); baseload,baseheat,baseci=b.thermal_and_load(s,dt,w,False)
 oldled=s.greenhouse_free_programme_m2.sum()*55/1000/8766; oldras=s.seafood_gross_t_yr.sum()*22.5/8766; nonfarm_load=baseload-oldled-oldras
 dry_alfa=b.seasonal_hourly_total(yrs,months,h['alfalfa_wet_t_yr']*h['alfalfa_water_removed_fraction']*h['dryer_MWh_per_t_water_removed'],[5,6,7,8,9],slot)
 dry_digest=b.seasonal_hourly_total(yrs,months,h['digestate_water_removed_t_yr']*h['dryer_MWh_per_t_water_removed'],[3,4,5,6,7,8,9,10],slot)
 dry_other=b.seasonal_hourly_total(yrs,months,h['other_farm_water_removed_t_yr']*h['dryer_MWh_per_t_water_removed'],list(range(1,13)),slot)
 dig_t=(p['feed_and_biogas']['manure_wet_t_yr_potential']+p['feed_and_biogas']['plant_waste_wet_t_yr_potential'])*p['feed_and_biogas']['collection_fraction']*h['digester_thermal_MWh_per_t_input']
 # Per-site unit area hourly crop profiles, daylight-based DLI and LED heat. Local civil-day binning (DST safe).
 profiles=[]; crop_LED_annual={c[0]:0. for c in CROPS}; daycounts=np.bincount(dayid); solardenom=np.bincount(dayid,weights=eligible.astype(float)); daylight=[]
 for row,(temp,ghi,*_) in zip(s.itertuples(),w):
  solarD=np.bincount(dayid,weights=ghi*3600*SETTINGS['PAR_umol_J']*SETTINGS['canopy_solar_transmission']/1e6)
  fixed=np.full(N,row.population_working_estimate*h['hot_water_litres_resident_day']*h['hot_water_rise_K']*4.186/3600/24/1000)+np.maximum(0,h['space_heat_reference_C']-temp)*row.population_working_estimate/h['household_residents']*h['household_space_heat_UA_kW_per_K']/1000+row.population_working_estimate/14097*(dig_t/8766+dry_alfa+dry_digest+dry_other)
  crop_req=np.zeros(N); crop_led=np.zeros(N); retained=np.zeros(N); fish_req=np.zeros(N); fish_aux=0.; dli_a=[]
  for name,share,yield_,price,var,cap,fte,dli,td,tn,active_months in CROPS:
   active=np.isin(months,active_months); daylight_target=np.maximum(0,dli-solarD); led_umol=np.minimum(SETTINGS['LED_max_umol_m2_s'],daylight_target/np.maximum(solardenom,1)/.0036)[dayid]*eligible*active
   # Citrus cold-season protection, not continuous forced flowering; blueberry dormancy Dec–Jan.
   if name=='citrus':led_umol*=np.isin(months,[3,4,5,6,7,8,9,10]);
   if name=='blueberry':led_umol*=~np.isin(months,[12,1]);
   power=led_umol/SETTINGS['LED_umol_J']; crop_LED_annual[name]+=power.sum()/16000*row.it_mw/s.it_mw.sum(); setpoint=np.where(night,tn,td); setpoint=np.where(active,setpoint,5.)
   if name=='blueberry':setpoint=np.where(np.isin(months,[12,1]),5.,setpoint)
   before=np.maximum(0,np.where(night,SETTINGS['night_U_W_m2K'],SETTINGS['day_U_W_m2K'])*np.maximum(0,setpoint-temp)-ghi*SETTINGS['greenhouse_solar_heat_fraction']); used=np.minimum(before,power*SETTINGS['LED_heat_retention']); crop_req+=share*(before-used);crop_led+=share*power;retained+=share*used
   achieved=solarD+np.bincount(dayid,weights=led_umol*.0036); actday=np.bincount(dayid,weights=active.astype(float))>0; dli_a.append((name,float((achieved[actday]>=dli-1e-8).mean()),float(achieved[actday].mean())))
  for name,share,yield_,loss,price,fcr,feedprice,var,cap,fte,tset,kwh in FISH:
   fish_req+=share*(SETTINGS['ras_base_W_m2']+SETTINGS['ras_temp_W_m2K']*np.maximum(0,tset-temp));fish_aux+=share*yield_*kwh
  profiles.append((fixed,crop_req,crop_led,retained,fish_req,fish_aux,temp));daylight.extend([dict(site=row.site_id,crop=a,dli_target_day_fraction=c,average_achieved_mol_m2_day=d) for a,c,d in dli_a])
 pd.DataFrame(daylight).to_csv(O/'DLI_achievement.csv',index=False)
 if args.emergency:
  from emergency_co2_v9_14 import screen
  screen(s,dt,w,profiles,heat_dispatch,SETTINGS,p,feed,R,O);return
 # Screen explicit combinations, no mandatory 40/60 split. All food allocations from saleable harvest; vegetables only peppers/leafy.
 candidates=sorted(set([(18,6),(20,6),(25,8),(30,10),(40,12),(50,15),(60,20),(80,25),(100,30),(150,40),(200,50),(300,60)]+[(ga,ra) for ga in (20,30,40,50,60) for ra in (6,12,18,24,30)]))
 def thermal(gha,ras,stress=0,heatfrac=1.,storehours=6,retain_led=True):
  load=nonfarm_load.copy()+SETTINGS['fibre_extra_power_MW']; totals=np.zeros((12,N));cis={}; site_rows=[]
  for row,prof in zip(s.itertuples(),profiles):
   fixed,gh,led,ret,fish,fish_aux,temp=prof; share=row.it_mw/s.it_mw.sum(); ga=gha*10000*share; ra=ras*10000*share; cap=row.it_mw*.84*.88*storehours
   # +stress conservatively increases all crop/fish heat by U*delta; base fixed demand also stressed for space heat.
   gh=(gh+(0 if retain_led else ret)+stress*SETTINGS['day_U_W_m2K'])*ga/1e6; fi=(fish+stress*SETTINGS['ras_temp_W_m2K'])*ra/1e6; fx=fixed+stress*row.population_working_estimate/h['household_residents']*h['household_space_heat_UA_kW_per_K']/1000
   avail=np.full(N,row.it_mw*.84*.88*heatfrac); t=heat_dispatch(fx,gh,fi,avail,cap,.95,.001); gap=np.maximum(0,fx-t[0])+np.maximum(0,gh-t[1])+np.maximum(0,fi-t[2]); farmgap=np.maximum(0,gh-t[1])+np.maximum(0,fi-t[2]);
   ledmw=led*ga/1e6; load+=ledmw+ga*SETTINGS['greenhouse_aux_kWh_m2_yr']/1000/8766+ra*fish_aux/1000/8766+SETTINGS['thermal_distribution_aux_fraction']*t[3]
   totals[0]+=fx;totals[1]+=gh;totals[2]+=fi;totals[3]+=t[0]+t[1]+t[2];totals[4]+=gap;totals[5]+=farmgap;totals[6]+=ledmw;totals[7]+=ret*ga/1e6 if retain_led else 0;totals[8]+=t[5];totals[9]+=np.maximum(0,fi-t[2]);totals[10]+=ledmw*(prof[-1]*0+1)*(w[list(s.site_id).index(row.site_id)][1]<5);totals[11]+=t[4];
   assert abs(avail.sum()-t[3].sum()-t[5].sum())<1e-5; assert abs((t[3].sum()-(t[0]+t[1]+t[2]).sum())-(t[4][-1]+np.sum(np.r_[0.,t[4][:-1]])*.001+(1-.95)*t[7].sum()+(1/.95-1)*t[6].sum()))<1e-5
   cis[row.site_id]={'residual_heat_MW':np.maximum(0,row.it_mw*1.05-t[3]),'recoverable_surplus_MW':t[5],'drying_active':baseci[row.site_id]['drying_active'],'site_it_mw':row.it_mw}
   site_rows.append(dict(site=row.site_id,greenhouse_ha=ga/10000,ras_ha=ra/10000,winter_min_outdoor_C=float(temp[np.isin(months,[12,1,2])].min()-stress),peak_unmet_MW=gap.max(),unmet_MWh_16yr=gap.sum(),fish_unmet_MWh_16yr=np.maximum(0,fi-t[2]).sum(),storage_MWh=cap))
  veg=sum(gha*10000*c[1]*c[2]*.85 for c in CROPS if c[0] in ('sweet_pepper','leafy_greens')); sea=sum(ras*10000*c[1]*c[2]*c[3] for c in FISH)
  result=dict(greenhouse_ha=gha,ras_ha=ras,vegetable_saleable_t=veg/1000,seafood_saleable_t=sea/1000,food_minimum_met=veg>=14097*146 and sea>=14097*46,heat_request_GWh_yr=totals[:3].sum()/16000,useful_GPU_heat_GWh_yr=totals[3].sum()/16000,remaining_GPU_heat_GWh_yr=totals[8].sum()/16000,heat_shortfall_MWh_16yr=totals[4].sum(),farm_shortfall_MWh_16yr=totals[5].sum(),fish_shortfall_MWh_16yr=totals[9].sum(),peak_shortfall_MW=totals[4].max(),winter_shortfall_MWh_16yr=totals[4,np.isin(months,[12,1,2])].sum(),LED_GWh_yr=totals[6].sum()/16000,LED_useful_heat_GWh_yr=totals[7].sum()/16000,LED_dark_electricity_pct=100*totals[10].sum()/max(totals[6].sum(),1),heat_only_feasible=totals[4].max()<1e-8,pre_cooling_electricity_GWh_yr=load.sum()/16000)
  return result,load,cis,totals,site_rows
 screen=[]
 if args.case!='heat_max':candidates={'balanced':[(40,12)],'starter':[(20,6)],'extended_storage':[(20,30)]}[args.case]
 for ga,ra in candidates:
  a,*_=thermal(ga,ra);screen.append(dict(storage_hours=6,**a));print('thermal',ga,ra,a['heat_shortfall_MWh_16yr'],a['food_minimum_met'],flush=True)
  if ga<=80 and ra<=30:
   z,*_=thermal(ga,ra,storehours=24);screen.append(dict(storage_hours=24,**z))
 screen=pd.DataFrame(screen);screen.to_csv(O/'thermal_size_screen.csv',index=False)
 # Select largest useful heat among strict heat-only and community minima. If none, select lowest shortfall per fulfilled-food design and price backup explicitly.
 storage_hours=24 if args.case=='extended_storage' else 6
 feasible=screen[screen.food_minimum_met & screen.heat_only_feasible & screen.storage_hours.eq(storage_hours)]; backed=False
 if len(feasible): sel=feasible.sort_values('useful_GPU_heat_GWh_yr').iloc[-1]
 else: sel=screen[screen.food_minimum_met & screen.storage_hours.eq(storage_hours)].sort_values('heat_shortfall_MWh_16yr').iloc[0];backed=True
 ga,ra=float(sel.greenhouse_ha),float(sel.ras_ha); result,load,cis,tot,site_rows=thermal(ga,ra,storehours=storage_hours);pd.DataFrame(site_rows).to_csv(O/'selected_site_heat.csv',index=False)
 # Explicit auxiliary resistance on downstream heat loop (not GPU cooling); 98% efficiency, no hidden unmet heat.
 load+=tot[4]/.98; result['aux_heat_MWh_yr']=tot[4].sum()/16;result['aux_peak_MW']=tot[4].max()/.98
 stress=[]
 for label,st,hf,sh,ledkeep in [('selected',0,1,storage_hours,True),('no_LED_heat',0,1,storage_hours,False),('no_storage',0,1,0,True),('cold_3K',3,1,storage_hours,True),('70pct_IT_heat',0,.7,storage_hours,True),('cold_3K_70pct_IT_heat',3,.7,storage_hours,True)]:
  a,*_=thermal(ga,ra,st,hf,sh,ledkeep);stress.append(dict(case=label,**a))
 pd.DataFrame(stress).to_csv(O/'thermal_stress.csv',index=False)
 # Annual food output and protected resident allocations; no assumed ratio.
 output=[]; vegneed=14097*146; fishneed=14097*46; crf=b.annualize(.07,25)
 for name,share,yield_,price,var,cap,fte,dli,td,tn,months_ in CROPS:
  area=ga*10000*share; gross=area*yield_; net=gross*.85; localqty=net*vegneed/result['vegetable_saleable_t']/1000 if name in ('sweet_pepper','leafy_greens') else 0
  assert localqty<=net+1e-6
  jobs=area/10000*fte; cost=area*cap; output.append(dict(product=name,area_m2=area,gross_kg=gross,saleable_kg=net,resident_kg=localqty,sale_kg=net-localqty,price_eur_kg=price,capital_eur=cost,FTE=jobs,nonlabor_cost_eur=gross*var,packing_eur=net*.16,feed_kg=0,annualized_capital_eur=cost*crf,maintenance_eur=cost*.025,payroll_eur=jobs*35000,water_m3=gross*.02))
 for name,share,yield_,loss,price,fcr,feedprice,var,cap,fte,tset,kwh in FISH:
  area=ra*10000*share;gross=area*yield_;net=gross*loss; localqty=net*fishneed/result['seafood_saleable_t']/1000; jobs=gross/100000*fte; cost=area*cap
  output.append(dict(product=name,area_m2=area,gross_kg=gross,saleable_kg=net,resident_kg=localqty,sale_kg=net-localqty,price_eur_kg=price,capital_eur=cost,FTE=jobs,nonlabor_cost_eur=gross*(fcr*feedprice+var),packing_eur=net*.16,feed_kg=gross*fcr,annualized_capital_eur=cost*crf,maintenance_eur=cost*.025,payroll_eur=jobs*35000,water_m3=area*3.5))
 q=pd.DataFrame(output);q['LED_kWh_m2_yr']=q['product'].map(crop_LED_annual).fillna(0);q['gross_sales_eur']=q.sale_kg*q.price_eur_kg;q['annual_nonpower_cost_eur']=q[['nonlabor_cost_eur','packing_eur','annualized_capital_eur','maintenance_eur','payroll_eur']].sum(axis=1);q['net_contribution_before_power_eur']=q.gross_sales_eur-q.annual_nonpower_cost_eur;q['full_harvest_nonpower_breakeven_eur_kg']=q.annual_nonpower_cost_eur/q.saleable_kg;q['after_free_allocation_nonpower_breakeven_eur_kg']=q.annual_nonpower_cost_eur/q.sale_kg;q.to_csv(O/'food_and_cost_ledger.csv',index=False)
 assert abs(q.resident_kg.sum()-14097*(146+46))<1e-5;assert (q.sale_kg>=-1e-6).all()
 # Standalone added commercial module (all sold, no resident allocation), using assumed incremental electricity charge; no double counting when using integrated finance.
 marginal=[]
 for _,x in q.iterrows():
  if x['product'] in [c[0] for c in FISH]:
   unit_kwh=next(c[-1] for c in FISH if c[0]==x['product']);power=x.gross_kg*unit_kwh/1000
  else: power=x.area_m2*(crop_LED_annual[x['product']]+SETTINGS['greenhouse_aux_kWh_m2_yr'])/1000
  for ep in (30,75,114):
   for pm in (.75,1,1.35,2):
    sales=x.saleable_kg*x.price_eur_kg*pm; cost=x.annual_nonpower_cost_eur+power*ep
    marginal.append(dict(product=x['product'],area_m2=x.area_m2,price_multiplier=pm,price_eur_kg=x.price_eur_kg*pm,incremental_electricity_eur_MWh=ep,sales_eur_yr=sales,cost_eur_yr=cost,net_profit_eur_yr=sales-cost,break_even_eur_kg=cost/x.saleable_kg,profit_per_area_eur_m2_yr=(sales-cost)/x.area_m2,scope='standalone replicated commercial module; crop-specific weather-driven lighting, no additional land, tax or shared infrastructure; must pass winter heat screen'))
 pd.DataFrame(marginal).to_csv(O/'commercial_module_margin_sensitivity.csv',index=False)
 # Replace existing farm nonpower annual equivalent exactly, not double count. Additional staffing not embedded in nonfarm is separate sensitivity.
 oldfarm=pd.read_csv(R/'V9_8_RESULTS/measure_cost_carbon.csv');print(oldfarm.columns,flush=True)
 oldfarmcost=float(oldfarm.loc[oldfarm.measure.isin(['Greenhouses','Aquaculture']),'recorded_net_nonpower_eur'].sum())
 basefin=pd.read_csv(R/'V9_11_RESULTS/portfolio_finance_base_summary.csv').set_index('solar_MW');netnew=q.annual_nonpower_cost_eur.sum()-q.gross_sales_eur.sum();storecap=s.it_mw.sum()*.84*.88*storage_hours; extraassets=storecap*1000*30+SETTINGS['fibre_capex_eur']+SETTINGS['thermal_loop_capex_eur'];extraannual=extraassets*crf+storecap*1000*30*.01+SETTINGS['fibre_capex_eur']*.03+SETTINGS['thermal_loop_capex_eur']*.02
 mult=json.loads((R/'V9_RESULTS/V9_ASSUMPTIONS_AND_STATUS.json').read_text())['regional_proxy_speed_factor'];wind=v.wind_with_multiplier(s,w,mult);cool.CASES=[x for x in cool.CASES if x['id']=='expanded_55C_3C_Nminus1_quiet_night'];dispatch=[];fin=[]
 for mw in (200,300,400,500,660):
  r['solar_MW']=mw; pv,_=b.renewable_profiles(s,w); c,aux=cool.run_cooling(s,dt,w,cis,pv_mwp=mw);d=b.network_dispatch(dt,load+aux,pv,wind,feed);assert d.net_balance_error_MWh.abs().max()<1e-4;d.to_csv(O/f'expanded_{mw}_annual_dispatch.csv',index=False);c.to_csv(O/f'expanded_{mw}_cooling.csv',index=False);avg=d.mean(numeric_only=True);assets=f.pv_asset_cost({'wind':200*f.F['renewables_wind_CAPEX_eur_per_MW'],'solar_PV':mw*f.F['renewables_solar_CAPEX_eur_per_MW']},620*f.F['battery_CAPEX_eur_per_MWh'],.07)/f.apv(.07)
  cost=assets+avg.grid_import*114-avg.grid_export*(30*.93-.641653);old=basefin.loc[mw];oldpower=old.net_power_cost_eur_MWh*old.local_load_MWh_yr;delta=cost-oldpower;dgrid=avg.grid_import-old.imports_MWh_yr if 'imports_MWh_yr' in old else avg.grid_import-pd.read_csv(R/('V9_8_RESULTS' if mw>=400 else 'V9_10_RESULTS')/(('central' if mw==660 else f'solar_{mw}')+'_annual_dispatch.csv')).grid_import.mean()
  dispatch.append(dict(solar_MW=mw,load_MWh_yr=avg.load,import_MWh_yr=avg.grid_import,export_MWh_yr=avg.grid_export,curtailment_MWh_yr=avg.curtailment,unserved_electric_MWh_16yr=d.unserved_MWh.sum(),unserved_cooling_MWh_16yr=c.cooling_unserved_MWh_16yr.sum(),power_cost_eur_yr=cost,power_cost_eur_MWh=cost/avg.load,delta_power_cost_eur_yr=delta,delta_grid_import_MWh_yr=dgrid,incremental_grid_emissions_t_at_0_1084=dgrid*.1084))
  for pl,pm in PRICE_LEVELS.items():
   netfarm=q.annual_nonpower_cost_eur.sum()-q.gross_sales_eur.sum()*pm; # negative is profit; add incremental cost to baseline finance gap
   for payroll_increment in (0.,.5,1.):
    # additional non-farm staffing vs previous 170 (100 IT +30 industrial +20 energy +20 distribution); avoid adding already embedded costs.
    extra_payroll=max(0,SETTINGS['baseline_nonfarm_FTE']-170)*35000*payroll_increment
    gap=old.incremental_finance_gap_eur_yr+netfarm-oldfarmcost+delta+extraannual+extra_payroll
    for occ in OCC:fin.append(dict(solar_MW=mw,price_case=pl,price_multiplier=pm,unpriced_nonfarm_payroll_fraction=payroll_increment,paid_occupancy=occ,existing_gap_eur_yr=old.incremental_finance_gap_eur_yr,replaced_farm_cost_eur_yr=oldfarmcost,new_food_sales_eur_yr=q.gross_sales_eur.sum()*pm,new_farm_cost_eur_yr=q.annual_nonpower_cost_eur.sum(),farm_net_margin_before_power_eur_yr=-netfarm,incremental_power_cost_eur_yr=delta,additional_thermal_fibre_cost_eur_yr=extraannual,additional_payroll_eur_yr=extra_payroll,adjusted_gap_eur_yr=gap,surcharge_eur_per_paid_GPU_h=gap/(34920*8760*occ)))
  print('dispatch',mw,avg.load,d.unserved_MWh.sum(),flush=True)
 pd.DataFrame(dispatch).to_csv(O/'expanded_power_portfolios.csv',index=False);ff=pd.DataFrame(fin);ff.to_csv(O/'expanded_finance.csv',index=False)
 assert np.allclose(ff.adjusted_gap_eur_yr,ff.surcharge_eur_per_paid_GPU_h*34920*8760*ff.paid_occupancy)
 result.update(case=args.case,storage_hours=storage_hours, farm_FTE=q.FTE.sum(),nonfarm_FTE=SETTINGS['baseline_nonfarm_FTE'],total_FTE=q.FTE.sum()+SETTINGS['baseline_nonfarm_FTE'],local_FTE=(q.FTE.sum()+SETTINGS['baseline_nonfarm_FTE'])*.8,sales_eur=q.gross_sales_eur.sum(),farm_cost_eur=q.annual_nonpower_cost_eur.sum(),old_farm_cost_eur=oldfarmcost,additional_thermal_fibre_cost_eur=extraannual,storage_MWh=storecap,selected_heat_only=not backed)
 (O/'selected_summary.json').write_text(json.dumps(result,indent=2,default=lambda x:x.item() if hasattr(x,'item') else str(x)));(O/'assumptions.json').write_text(json.dumps(dict(**SETTINGS,crops=CROPS,fish=FISH,price_multipliers=PRICE_LEVELS),indent=2));print(json.dumps(result,indent=2,default=str),flush=True)
if __name__=='__main__':main()
